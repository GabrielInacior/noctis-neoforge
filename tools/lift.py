"""Raise a finished single structure by D layers so a crypt can be built under its floor, and take the raise back off again.

A jigsaw template cannot place anything below its first layer, so a structure that wants rooms under its ground floor has to be built with the
floor D blocks above the template's bottom and spawned that much lower (start_height = -1 - D in worldgen/structure/<id>.json, the way
vesper_manor does with its 14-layer base). Every other pass of this project (castle_dress, flight_dress, redress, zones) works in the coordinates of the
unraised template, so castle_dress.dress() does:  unlift (if the file is raised) -> run every pass -> lift + build the undercroft.

    lift.is_lifted(name)      the NBT is taller than the unraised template
    lift.unlift(name)         drop the layers under the floor and move everything down by D (the crypt is rebuilt every run)
    lift.lift(name)           move everything up by D, grow the size and write start_height

Blocks, block entities (chests, spawners), entities and jigsaw markers keep their data; only positions change.
"""
import gzip
import io
import json
import sys
from pathlib import Path

import nbtlib as nb

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parents[1]
STRUCT = ROOT / 'src/main/resources/data/noctis/structure'
WORLDGEN = ROOT / 'src/main/resources/data/noctis/worldgen/structure'

# name: (layers added under the floor, height of the unraised template, start_height of the unraised template)
LIFT = {'blood_cathedral': (10, 52, -1)}


def _load(name):
    return nb.load(STRUCT / (name + '.nbt'))


def _save(f, name):
    buf = io.BytesIO()
    f.write(buf)
    (STRUCT / (name + '.nbt')).write_bytes(gzip.compress(buf.getvalue(), mtime=0))


def is_lifted(name):
    if name not in LIFT:
        return False
    d, h, _ = LIFT[name]
    return int(_load(name)['size'][1]) > h


def _shift(f, dy):
    for b in f['blocks']:
        p = [int(v) for v in b['pos']]
        p[1] += dy
        b['pos'] = nb.List[nb.Int]([nb.Int(v) for v in p])
    for e in f.get('entities', []):
        if 'blockPos' in e:
            p = [int(v) for v in e['blockPos']]
            p[1] += dy
            e['blockPos'] = nb.List[nb.Int]([nb.Int(v) for v in p])
        if 'pos' in e:
            p = [float(v) for v in e['pos']]
            p[1] += dy
            e['pos'] = nb.List[nb.Double]([nb.Double(v) for v in p])


def _start_height(name, v):
    p = WORLDGEN / (name + '.json')
    j = json.loads(p.read_text())
    if j.get('start_height') != {'absolute': v}:
        j['start_height'] = {'absolute': v}
        p.write_text(json.dumps(j, indent=2))


def unlift(name):
    if not is_lifted(name):
        return False
    d, h, sh = LIFT[name]
    f = _load(name)
    keep = [b for b in f['blocks'] if int(b['pos'][1]) >= d]
    f['blocks'] = nb.List[nb.Compound](keep)
    _shift(f, -d)
    f['size'] = nb.List[nb.Int]([f['size'][0], nb.Int(h), f['size'][2]])
    _save(f, name)
    return True


def lift(name):
    d, h, sh = LIFT[name]
    f = _load(name)
    assert int(f['size'][1]) == h, 'already raised'
    _shift(f, d)
    f['size'] = nb.List[nb.Int]([f['size'][0], nb.Int(h + d), f['size'][2]])
    _save(f, name)
    _start_height(name, sh - d)
    return d


def commit(f, t, before, tiles, G):
    """Write the cells of t.b that differ from `before` into the NBT file object f (palette entries are appended); tiles = {pos: Compound} block entities
    for chests, barrels and spawners placed in this pass."""
    pal = f['palette']
    index = {}
    for i, c in enumerate(pal):
        index.setdefault(G.state_key(c), i)
    by_pos = {tuple(int(v) for v in b['pos']): b for b in f['blocks']}
    n = 0
    for pos, k in t.b.items():
        if before.get(pos) == k:
            continue
        b = by_pos.get(pos)
        if b is not None and 'nbt' in b and pos not in tiles:
            continue
        if k not in index:
            pal.append(G.state_compound(k))
            index[k] = len(pal) - 1
        if b is None:
            b = nb.Compound(pos=nb.List[nb.Int]([nb.Int(v) for v in pos]))
            f['blocks'].append(b)
            by_pos[pos] = b
        b['state'] = nb.Int(index[k])
        n += 1
    for pos, tile in tiles.items():
        b = by_pos.get(pos)
        if b is not None:
            b['nbt'] = tile
    return n
