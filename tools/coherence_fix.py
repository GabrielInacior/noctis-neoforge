"""Repair the hard defects tools/coherence_lint.py finds in finished templates: a lectern or a chair that looks into a wall, a wall rack with air behind it, a wall
sign or banner on nothing. Each one is turned to a side where it works (its back to a wall, its front free) and removed when it has no such side.

    python tools/coherence_fix.py                 every structure outside the towns
    python tools/coherence_fix.py plague_asylum   only those
    python tools/coherence_fix.py --dry           what would change

It works on the stitched structure (a piece on a tile border looks at the neighbouring tile) and writes back into the tile that owns the block, so it cannot be
folded into the per-file tools/structure_repair.py. Run it after tools/book_pass.py (the lecterns are placed there); tools/regen_structure.sh does. Idempotent.
Block entities of a removed block go with it; a rack or a prop of two blocks loses both halves.
"""
import copy
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import coherence_lint as CL  # noqa: E402
import audit_structures as AS  # noqa: E402


def apply(path, patches):
    """patches: {(x, y, z): ('face', f) | ('remove', None)} in the piece's own coordinates. Returns the number of blocks changed."""
    import nbtlib as nb
    import gore_dressing as GD
    path = Path(path)
    f = nb.load(path)
    pal = f['palette']
    keys = []
    for c in pal:
        props = c.get('Properties')
        keys.append(str(c['Name']) + ('|' + ','.join(f'{k}={v}' for k, v in props.items()) if props else ''))
    index = {k: i for i, k in reversed(list(enumerate(keys)))}
    if 'minecraft:air' not in index:
        pal.append(nb.Compound(Name=nb.String('minecraft:air')))
        index['minecraft:air'] = len(pal) - 1
    n = 0
    moves = {pos: pt for pos, pt in patches.items() if pt[0] == 'move'}
    carried = {}
    for b in f['blocks']:
        pos = tuple(int(v) for v in b['pos'])
        if pos in moves:
            carried[pos] = (int(b['state']), b.get('nbt'))
    placed = {}
    for src, mv in moves.items():
        dst = mv[1]
        state, tag = carried[src]
        if len(mv) > 2 and mv[2]:
            c = pal[state]
            new = {k: str(v) for k, v in dict(c.get('Properties') or {}).items()}
            new['facing'] = mv[2]
            key = str(c['Name']) + '|' + ','.join(f'{k}={v}' for k, v in new.items())
            if key not in index:
                nc = nb.Compound(Name=nb.String(str(c['Name'])))
                nc['Properties'] = nb.Compound({k: nb.String(v) for k, v in new.items()})
                pal.append(nc)
                index[key] = len(pal) - 1
            state = index[key]
        placed[dst] = (state, tag)
    places = {pos: pt for pos, pt in patches.items() if pt[0] == 'put'}
    seen = set()
    for b in f['blocks']:
        pos = tuple(int(v) for v in b['pos'])
        if pos in placed:
            b['state'] = nb.Int(placed[pos][0])
            if placed[pos][1] is not None:
                b['nbt'] = placed[pos][1]
            seen.add(pos)
            n += 1
            continue
        patch = patches.get(pos)
        if not patch:
            continue
        op, face = patch[0], patch[1]
        if op == 'put':
            continue
        if op == 'move':
            b['state'] = nb.Int(index['minecraft:air'])
            if 'nbt' in b:
                del b['nbt']
            n += 1
            continue
        if op == 'remove-if':
            if not str(pal[int(b['state'])]['Name']).endswith(':' + face):
                continue
            op = 'remove'
        if op == 'remove':
            b['state'] = nb.Int(index['minecraft:air'])
            if 'nbt' in b:
                del b['nbt']
            n += 1
            continue
        c = pal[int(b['state'])]
        name = str(c['Name'])
        new = {k: str(v) for k, v in dict(c.get('Properties') or {}).items()}
        new['facing'] = face
        key = name + '|' + ','.join(f'{k}={v}' for k, v in new.items())
        if key not in index:
            nc = nb.Compound(Name=nb.String(name))
            nc['Properties'] = nb.Compound({k: nb.String(v) for k, v in new.items()})
            pal.append(nc)
            index[key] = len(pal) - 1
        b['state'] = nb.Int(index[key])
        n += 1
    srcs = {}
    for pos, act in places.items():
        _, block, props, book = act
        key = block + '|' + ','.join(f'{k}={v}' for k, v in props.items())
        if key not in index:
            nc = nb.Compound(Name=nb.String(block if ':' in block else 'noctis:' + block))
            if props:
                nc['Properties'] = nb.Compound({k: nb.String(v) for k, v in props.items()})
            pal.append(nc)
            index[key] = len(pal) - 1
        tag = None
        if book:
            sf = nb.load(book[0])
            for b in sf['blocks']:
                if tuple(int(v) for v in b['pos']) == book[1] and 'nbt' in b:
                    tag = copy.deepcopy(b['nbt'])
        done = False
        for b in f['blocks']:
            if tuple(int(v) for v in b['pos']) == pos:
                b['state'] = nb.Int(index[key])
                if tag is not None:
                    b['nbt'] = tag
                done = True
        if not done:
            e = nb.Compound(pos=nb.List[nb.Int]([nb.Int(v) for v in pos]), state=nb.Int(index[key]))
            if tag is not None:
                e['nbt'] = tag
            f['blocks'].append(e)
        n += 1
    for dst, (state, tag) in placed.items():
        if dst in seen:
            continue
        e = nb.Compound(pos=nb.List[nb.Int]([nb.Int(v) for v in dst]), state=nb.Int(state))
        if tag is not None:
            e['nbt'] = tag
        f['blocks'].append(e)
        n += 1
    GD.save(f, path)
    return n


def plan(sid):
    res = CL.lint(sid)
    by_file = defaultdict(dict)
    for fx in res['fixes']:
        gx, gy, gz = fx['pos']
        for o, path, size in res['pieces']:
            if all(o[i] <= fx['pos'][i] < o[i] + size[i] for i in range(3)):
                local = (gx - o[0], gy - o[1], gz - o[2])
                act = ('face', fx['facing']) if fx['op'] == 'face' else ('remove', None)
                if fx['op'] == 'put':
                    book = None
                    if fx.get('book'):
                        bp = fx['book']
                        for o2, path2, size2 in res['pieces']:
                            if all(o2[i] <= bp[i] < o2[i] + size2[i] for i in range(3)):
                                book = (path2, (bp[0] - o2[0], bp[1] - o2[1], bp[2] - o2[2]))
                                break
                        if book is None:
                            break
                    act = ('put', fx['block'], fx['props'], book)
                    if fx['two']:
                        upper = dict(fx['props'], half='upper')
                        by_file[path][(local[0], local[1] + 1, local[2])] = ('put', fx['block'], upper, None)
                if fx['op'] == 'move':
                    t = fx['to']
                    if not all(o[i] <= t[i] < o[i] + size[i] for i in range(3)):
                        if 'lectern' in fx['name']:
                            break                      # a lectern is never taken away; one whose new place is in another tile stays
                        act = ('remove', None)
                    else:
                        tl = (t[0] - o[0], t[1] - o[1], t[2] - o[2])
                        act = ('move', tl, fx['facing'] if ('lectern' in fx['name'] or 'chest' in fx['name']) else None)
                        if fx['two']:
                            by_file[path][(local[0], local[1] + 1, local[2])] = ('move', (tl[0], tl[1] + 1, tl[2]))
                by_file[path][local] = act
                if fx['op'] == 'remove' and fx['kind'] == 'rack_open':
                    by_file[path][(local[0], local[1] + 1, local[2])] = ('remove-if', fx['name'])
                break
    return sid, res['counts'], by_file


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    dry = '--dry' in sys.argv
    singles, dun = AS.structure_ids()
    ids = args or singles + dun
    from multiprocessing import Pool
    with Pool(min(6, len(ids))) as pool:
        plans = pool.map(plan, ids, chunksize=1)
    total = 0
    def reach(sid):
        iss = AS.audit(sid)['issues']
        return len(iss.get('unreach_floor', [])) + len(iss.get('unreach_chest', []))
    for sid, counts, by_file in plans:
        faced = removed = 0
        tables = [(path, pos) for path, patches in by_file.items() for pos, act in patches.items() if act[0] == 'put']
        before = reach(sid) if tables and not dry else 0
        for path, patches in by_file.items():
            real = {}
            for pos, act in patches.items():
                if act[0] == 'remove-if':
                    continue
                real[pos] = act
            # the upper half of a removed two-block rack goes with it
            for pos, act in patches.items():
                if act[0] == 'remove-if' and real.get((pos[0], pos[1] - 1, pos[2]), ('',))[0] == 'remove':
                    real[pos] = act
            faced += sum(1 for a in real.values() if a[0] in ('face', 'move', 'put'))
            removed += sum(1 for a in real.values() if a[0] in ('remove', 'remove-if'))
            if real and not dry:
                apply(path, real)
        if tables and not dry and reach(sid) > before:
            # a new piece closed a way the audit's flood fill needed: they all come off, then each is put back alone and kept only if the reach holds
            for path, pos in tables:
                apply(path, {pos: ('remove', None)})
            kept = 0
            groups = {}
            for path, patches in by_file.items():
                for pos, act in patches.items():
                    if act[0] == 'put' and act[2].get('half') != 'upper':
                        groups[(path, pos)] = [(path, pos, act)] + ([(path, (pos[0], pos[1] + 1, pos[2]), patches[(pos[0], pos[1] + 1, pos[2])])]
                                                                    if (pos[0], pos[1] + 1, pos[2]) in patches and patches[(pos[0], pos[1] + 1, pos[2])][0] == 'put' else [])
            for key, grp in groups.items():
                for path, pos, act in grp:
                    apply(path, {pos: act})
                if reach(sid) > before:
                    for path, pos, act in grp:
                        apply(path, {pos: ('remove', None)})
                else:
                    kept += 1
            print(f'{sid:26} pieces that cut a room off were taken back one by one: {kept} of {len(groups)} kept')
            faced -= len(tables) - kept
        if faced or removed:
            print(f'{sid:26} turned {faced:3}  removed {removed:3}')
        total += faced + removed
    print(('would change ' if dry else 'changed ') + f'{total} blocks')


if __name__ == '__main__':
    main()
