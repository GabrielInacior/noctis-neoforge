"""Close the gaps in glass panes and bars across every structure template.

Why this exists: pieces of jigsaw structures are placed with flag 16 (no shape update), so a pane keeps exactly the
north/east/south/west flags written in its NBT. The generators resolved those flags with a rule that treated most
Noctis blocks as "not solid", so a pane at a corner did not reach the wall behind it and left a hole where vanilla
would draw an L. This pass recomputes the four flags of every pane and bar with the vanilla rule
(IronBarsBlock.attachsTo): a pane attaches to another pane or bar, to a wall, and to any block whose face is sturdy
(here: an opaque full cube, or a glass block).

    python tools/pane_fix.py              # fix every template under data/noctis/structure
    python tools/pane_fix.py --dry        # only count what would change
    python tools/pane_fix.py name ...     # only these ids (file stem)

Neighbours outside a template are unknown, so a flag that points outside the piece is left as written. The pass is
idempotent. Run it after any generator or dressing pass that adds, removes or moves panes or the walls behind them.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nbtlib as nb  # noqa: E402

import gore_dressing as GD  # noqa: E402
import structures as S  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
STRUCT = ROOT / 'src/main/resources/data/noctis/structure'
DIRS = {'north': (0, -1), 'south': (0, 1), 'west': (-1, 0), 'east': (1, 0)}
NOT_WALL = ('crucifix', 'torch', 'sign', 'banner')


def bare(k):
    name = k.split('|')[0]
    return name.split(':')[-1]


# Lancet (the tall tracery windows) extends IronBarsBlock but its ids do not end in _pane.
LANCET = ('vesper_chalice', 'vesper_moon', 'frost_moon', 'dawn_sun')


def is_pane(k):
    n = bare(k)
    return n.endswith('_pane') or n.endswith('bars') or n in LANCET


def is_wall(k):
    n = bare(k)
    return n.endswith('_wall') and not any(w in n for w in NOT_WALL)


_solid = {}


def sturdy(k):
    """The vanilla 'face is sturdy and not an exception' test, approximated from the block model."""
    if k in _solid:
        return _solid[k]
    n = bare(k)
    if n in ('air', 'cave_air', 'void_air'):
        r = False
    elif n.endswith('glass') or n == 'tinted_glass':
        r = True   # a full glass block has a full collision shape
    elif any(w in n for w in ('leaves', 'shulker', 'barrier', 'pumpkin', 'melon', 'piston')):
        r = False   # the exceptions of Block.isExceptionForConnection
    else:
        r = bool(S.full_cube(k))
    _solid[k] = r
    return r


def attaches(k):
    return is_pane(k) or is_wall(k) or sturdy(k)


def key_of(c):
    name = str(c['Name'])
    props = c.get('Properties')
    return name + ('|' + ','.join(f'{k}={v}' for k, v in props.items()) if props else '')


def fix(path, dry=False):
    f = nb.load(path)
    pal = f['palette']
    keys = [key_of(c) for c in pal]
    pane_ids = {i for i, k in enumerate(keys) if is_pane(k)}
    if not pane_ids:
        return 0, 0
    sx, sy, sz = (int(v) for v in f['size'])
    grid = {}
    for b in f['blocks']:
        grid[tuple(int(v) for v in b['pos'])] = b
    attach = {}
    changed = 0
    total = 0
    index = {k: i for i, k in reversed(list(enumerate(keys)))}
    for pos, b in grid.items():
        sid = int(b['state'])
        if sid not in pane_ids:
            continue
        total += 1
        x, y, z = pos
        name, _, props = keys[sid].partition('|')
        cur = dict(kv.split('=', 1) for kv in props.split(',')) if props else {}
        new = dict(cur)
        for d, (dx, dz) in DIRS.items():
            q = (x + dx, y, z + dz)
            if not (0 <= q[0] < sx and 0 <= q[2] < sz):
                continue   # outside the piece: unknown, keep what the generator wrote
            nbk = grid.get(q)
            if nbk is None:
                new[d] = 'false'
                continue
            nid = int(nbk['state'])
            if nid not in attach:
                attach[nid] = attaches(keys[nid])
            new[d] = 'true' if attach[nid] else 'false'
        if new != cur:
            changed += 1
            if dry or 'nbt' in b:
                continue
            k = name + '|' + ','.join(f'{a}={v}' for a, v in new.items())
            if k not in index:
                c = nb.Compound(Name=nb.String(name))
                c['Properties'] = nb.Compound({a: nb.String(v) for a, v in new.items()})
                pal.append(c)
                index[k] = len(pal) - 1
                keys.append(k)
            b['state'] = nb.Int(index[k])
    if changed and not dry:
        GD.save(f, path)
    return total, changed


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    dry = '--dry' in sys.argv
    files = sorted(STRUCT.rglob('*.nbt'))
    if args:
        files = [p for p in files if p.stem in args]
    tp = tc = n = 0
    for p in files:
        panes, changed = fix(p, dry)
        tp += panes
        tc += changed
        if changed:
            n += 1
            print(f'{str(p.relative_to(STRUCT)):56s} panes {panes:5d}  fixed {changed:5d}', flush=True)
    print(f'{"dry run: " if dry else ""}{tc} of {tp} panes and bars {"would change" if dry else "changed"} in {n} of {len(files)} templates')


if __name__ == '__main__':
    main()
