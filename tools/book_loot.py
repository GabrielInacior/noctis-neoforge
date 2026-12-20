"""Loot books and shelf books (phase 7b): the volumes also lie where a reader would look for them.

    python tools/book_loot.py <id> [<id> ...] [--dry]      one structure (every file of it: the single template, or every tile and variant of a dungeon-engine building)
    python tools/book_loot.py --all                         every structure that has a tools/book_texts/<id>.txt

Two things are done, both idempotent (a second run changes nothing; a regeneration of a template is repaired by running this again after tools/book_pass.py):

  * LOOT BOOKS. A few chests or barrels of the structure (at most `N_CHESTS` per placement, never two within 6 cells in a file) are the ones of its libraries, archives, studies, treasuries
    and vaults: the cells where the book pass recorded the notices of a `study`, `hoard`, `vault` or `store` set, or, in a building whose chests carry room tables, the tables whose name says
    library, archive, scribe, records, chancery, treasury, vault, tithe, chaplain, moot and so on. Their `LootTable` becomes `noctis:chests/books/<id>/<original table with / as _>`, a wrapper
    written to data/noctis/loot_table/chests/books/<id>/ that first rolls the original table unchanged (a nested `minecraft:loot_table` entry) and then hands out one copy of one volume
    (`generation` 1, so the tooltip says "Copy of original"), chosen from four volumes of the building (volumes with `loot: 0` are never copied; a volume that no lectern holds, as in
    the werewolf den, is always in the wrapper of its chest). The copy has the same pages, the same translatable name and byline as the volume on its lectern (tools/book_items.py).
  * SHELF BOOKS. Every chiseled bookshelf of the structure is filled with two to five books: a copy of one of the building's volumes, or a plain book (vanilla `minecraft:book`), never the
    same volume twice on one shelf. The block-state flags `slot_N_occupied` are set to match, so the shelf is drawn full.

Existing hand-made content of those blocks is replaced only where the block is a chiseled bookshelf with no Items; a chest that already carries a `noctis:chests/books/` table is skipped.
"""
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import book_items as BI  # noqa: E402
import book_lore as BL  # noqa: E402
import book_pass as BP  # noqa: E402
import gore_dressing as GD  # noqa: E402
import nbtlib as nb  # noqa: E402
from nbtlib import Byte, Compound, Int, List, String  # noqa: E402

ROOT = HERE.parent
STRUCT = ROOT / 'src/main/resources/data/noctis/structure'
LOOT = ROOT / 'src/main/resources/data/noctis/loot_table/chests/books'
N_CHESTS = 5
SPREAD = 6
ROOMISH = re.compile(r'(library|archive|scribe|records|chancery|treasury|tithe|vault|chaplain|moot|taken|valuables|matron|confiscated|reliquary|gallery|donor|hoard|study|vestry)')
SETS_PREF = ['study', 'hoard', 'vault', 'store', 'hall', 'holy']
CHEST = re.compile(r'(chest|barrel)$')
PREFIX_BOOKS = 'noctis:chests/books/'


def h(*a):
    return int(hashlib.sha1('|'.join(map(str, a)).encode()).hexdigest()[:8], 16)


def volume_components(src, v, generation=1):
    """The item components of a copy of a volume, in the JSON form of a loot table's set_components."""
    keys = BL.vol_keys(src, v)
    base = f'{src.prefix}vol.{v["id"]}'
    return {
        'minecraft:written_book_content': {'title': v['title'], 'author': '', 'generation': generation, 'pages': [{'translate': k} for k in keys]},
        'minecraft:custom_name': {'translate': base + '.title', 'italic': False},
        'minecraft:lore': [{'translate': base + '.by', 'italic': False, 'color': 'gray'}],
    }


def book_entry(src, v):
    return {'type': 'minecraft:item', 'name': 'minecraft:written_book', 'weight': 1,
            'functions': [{'function': 'minecraft:set_components', 'components': volume_components(src, v)}]}


def wrapper(src, orig, vols, always=()):
    """A loot table that rolls `orig`, then one copy of every volume of `always` (volumes no lectern holds), then one copy of one of `vols`."""
    pools = [{'rolls': 1, 'entries': [{'type': 'minecraft:loot_table', 'value': orig}]}]
    pools += [{'rolls': 1, 'entries': [book_entry(src, v)]} for v in always]
    pools.append({'rolls': 1, 'entries': [book_entry(src, v) for v in vols]})
    return {'type': 'minecraft:chest', 'pools': pools}


def slug(orig):
    return orig.replace('noctis:', '').replace('minecraft:', 'mc_').replace('chests/', '').replace('/', '_')


def written_volumes(sid):
    """Ids of the volumes that a lectern holds, over every file of the structure."""
    have = set()
    for _name, files in BP.units(sid):
        for p in files:
            f = nb.load(p)
            for b in f['blocks']:
                n = b.get('nbt')
                if n is not None and str(n.get('id')) == 'minecraft:lectern':
                    m = re.search(r'\.vol\.([^.\']+)\.\d+', repr(n))
                    if m:
                        have.add(m.group(1))
    return have


def chests_of(f, names, anchors):
    """[(score, index, pos, table)] of the lootable chests and barrels of one file."""
    out = []
    for k, b in enumerate(f['blocks']):
        nm = names[int(b['state'])]
        n = b.get('nbt')
        if not CHEST.search(nm) or n is None or 'LootTable' not in n:
            continue
        t = str(n['LootTable'])
        if t.startswith(PREFIX_BOOKS):
            continue
        pos = tuple(int(v) for v in b['pos'])
        score = 0
        m = ROOMISH.search(t)
        if m:
            score += 100 if m.group(1) in ('library', 'archive', 'scribe', 'records', 'chancery', 'study') else 70
        if re.search(r'(armoury|armory|apothecary|larder|cellar|wardrobe|pups)', t):
            score -= 40                                              # a book is not what an armoury or a larder chest holds
        for rank, s in enumerate(SETS_PREF):
            for a in anchors.get(s, []):
                d = abs(a[0] - pos[0]) + abs(a[2] - pos[2]) + 4 * abs(a[1] - pos[1])
                if d <= 14:
                    score += max(0, (len(SETS_PREF) - rank) * (15 - d) // 3)
        out.append((score, k, pos, t))
    return out


def restore(f, names, sid):
    """Puts the original table back in every chest that an earlier run wrapped (so that a run chooses afresh and never adds to the last one)."""
    n = 0
    for b in f['blocks']:
        nbt = b.get('nbt')
        if nbt is None or 'LootTable' not in nbt or not str(nbt['LootTable']).startswith(PREFIX_BOOKS):
            continue
        tid = str(nbt['LootTable'])
        w = LOOT / sid / (tid.rsplit('/', 1)[1] + '.json')
        if not w.exists():
            raise FileNotFoundError(f'{tid}: wrapper {w} is missing; regenerate the template and run again')
        nbt['LootTable'] = String(json.loads(w.read_text(encoding='utf-8'))['pools'][0]['entries'][0]['value'])
        n += 1
    return n


def pick(cands, want, per_file=2):
    """The best candidates, spread (a chest is at least SPREAD cells from a chosen one of its file), at most `per_file` for one file."""
    out = []
    for sc, p, k, pos, t in sorted(cands, key=lambda c: (-c[0], str(c[1]), c[2])):
        if len(out) >= want:
            break
        if sum(1 for q in out if q[0] == p) >= per_file:
            continue
        if any(q[0] == p and abs(q[2][0] - pos[0]) + abs(q[2][2] - pos[2]) < SPREAD for q in out):
            continue
        out.append((p, k, pos, t))
    return out


def process(sid, dry=False):
    src = BL.Src(sid)
    vols = [v for v in BL.volumes(src) if v.get('loot', 1)]
    if not vols:
        return None
    held = written_volumes(sid)
    unplaced = [v for v in vols if v['id'] not in held]
    sites = json.loads(BP.SITES.read_text(encoding='utf-8')) if BP.SITES.exists() else {}
    units = BP.units(sid)
    loaded, restored = {}, 0
    for name, fs in units:
        for p in fs:
            f = nb.load(p)
            names = [str(c['Name']).split(':', 1)[1] for c in f['palette']]
            restored += restore(f, names, sid)
            loaded[p] = (f, names, str(p.relative_to(STRUCT)).replace('\\', '/'))
    chosen = []
    base_cnt = {}
    tiled = len(units) > 1
    want_total = N_CHESTS if tiled else max(3, N_CHESTS - 1)
    base_cands = []
    for name, fs in units:
        p = fs[0]
        f, names, rel = loaded[p]
        for sc, k, pos, t in chests_of(f, names, sites.get(rel, {})):
            base_cands.append((sc, p, k, pos, t))
    got = pick(base_cands, want_total, per_file=2 if tiled else want_total)
    chosen += got
    for name, fs in units:
        n = sum(1 for g in got if g[0] == fs[0])
        base_cnt[name] = n
        for p in fs[1:]:                                                        # the variants of a tile carry as many as its base
            f, names, rel = loaded[p]
            cs = [(sc, p, k, pos, t) for sc, k, pos, t in chests_of(f, names, sites.get(rel, {}))]
            chosen += pick(cs, n)
    pools = []
    for i, (p, k, pos, t) in enumerate(chosen):
        order = sorted(vols, key=lambda v: h(sid, i, v['id']))
        pools.append(order[:4])
    always = {}                                                                 # table id -> volumes it always holds (the ones no lectern holds)
    for v in unplaced:
        best = None
        for sc, p, k, pos, t in base_cands:
            m = sum(40 for s_ in v['sets'] if s_ in slug(t)) + (20 if ROOMISH.search(t) else 0)
            rel = loaded[p][2]
            for s_ in v['sets']:
                for a_ in sites.get(rel, {}).get(s_, []):
                    d_ = abs(a_[0] - pos[0]) + abs(a_[2] - pos[2]) + 4 * abs(a_[1] - pos[1])
                    if d_ <= 20:
                        m += (21 - d_) // 2
            m += sc // 10
            if best is None or m > best[0]:
                best = (m, p, k, pos, t)
        if best is None:
            continue
        _, p, k, pos, t = best
        if not any(c[0] == p and c[1] == k for c in chosen):
            chosen.append((p, k, pos, t))
            pools.append(sorted(vols, key=lambda x: h(sid, 'x', pos, x['id']))[:4])
        always.setdefault(f'{PREFIX_BOOKS}{sid}/{slug(t)}', []).append(v)
    tables = {}
    for (p, k, pos, t), vs in zip(chosen, pools):
        tid = f'{PREFIX_BOOKS}{sid}/{slug(t)}'
        if tid in tables:
            vs = tables[tid][1]
        tables[tid] = (t, vs)
        if not dry:
            loaded[p][0]['blocks'][k]['nbt']['LootTable'] = String(tid)
    if not dry:
        d = LOOT / sid
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True, exist_ok=True)
        for tid, (orig, vs) in tables.items():
            (d / (tid.rsplit('/', 1)[1] + '.json')).write_text(json.dumps(wrapper(src, orig, vs, always.get(tid, ())), indent=1) + '\n', encoding='utf-8')
    shelves = 0
    plain = Compound(id=String('minecraft:book'), count=Int(1))
    for name, fs in units:
        for p in fs:
            f, names, rel = loaded[p]
            for k, b in enumerate(f['blocks']):
                if names[int(b['state'])] != 'chiseled_bookshelf':
                    continue
                pos = tuple(int(v) for v in b['pos'])
                n = b.get('nbt')
                if n is not None and any(str(it.get('id')) not in ('minecraft:written_book', 'minecraft:book') for it in n.get('Items', [])):
                    continue
                rnd = h(sid, rel, pos)
                fill = 2 + rnd % 4
                slots = sorted({(rnd >> (3 * i)) % 6 for i in range(fill)})
                mine = sorted(vols, key=lambda v: h(sid, rel, pos, v['id']))
                items, used = [], 0
                for s in slots:
                    if used < len(mine) and h(sid, rel, pos, s) % 3 != 0:
                        v = mine[used]
                        used += 1
                        st = BI.stack(v['title'], BL.vol_keys(src, v), generation=1)
                    else:
                        st = Compound(plain)
                    st['Slot'] = Byte(s)
                    items.append(st)
                shelves += 1
                if dry:
                    continue
                props = {k2: str(v2) for k2, v2 in f['palette'][int(b['state'])].get('Properties', {}).items()}
                for s in range(6):
                    props[f'slot_{s}_occupied'] = 'true' if s in slots else 'false'
                b['state'] = Int(BP.pal_index(f, 'minecraft:chiseled_bookshelf', props))
                b['nbt'] = Compound(id=String('minecraft:chiseled_bookshelf'), Items=List[Compound](items), last_interacted_slot=Int(-1))
    if not dry:
        for p, (f, names, rel) in loaded.items():
            GD.save(f, p)
    return dict(chests=[(str(c[0].relative_to(STRUCT)), c[2], c[3]) for c in chosen], tables=len(tables), shelves=shelves, unplaced=[v['id'] for v in unplaced], restored=restored)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if '--all' in sys.argv:
        args = sorted(p.stem for p in (HERE / 'book_texts').glob('*.txt'))
    for sid in args:
        r = process(sid, dry='--dry' in sys.argv)
        if r is None:
            print(sid, 'no volumes')
            continue
        print(f'{sid:22s} {len(r["chests"])} loot chests ({r["tables"]} wrapper tables), {r["shelves"]} chiseled bookshelves filled, volumes with no lectern: {r["unplaced"]}')
        if '--dry' in sys.argv or '-v' in sys.argv:
            for c in r['chests']:
                print('   ', c)


if __name__ == '__main__':
    main()
