"""Lay every structure template out in one flat world, so they can be retouched by hand in creative mode.

    python tools/retouch_layout.py            # writes run/retouch/layout.json and docs/RETOUCH_MAP.md

The preview client scene `retouch` (./gradlew runClient -PnoctisPreview -PnoctisShowcase=retouch) reads that file, places every
template, labels it, saves the world and keeps the game open. After the world is closed, tools/retouch_apply.py compares the
world with the untouched copy and writes the changes back into the templates.

What is placed (all unrotated, so a block in the world maps to one block in a template):
  - every top-level template (the 75 single structures and the start piece of each settlement);
  - every dungeon, assembled from its tiles at the tile pitch the dungeon generator used (the jigsaw connectors show as the
    block they become), without the room variants (v/*.nbt), which stay as they are;
  - every settlement piece (towns/<id>/*.nbt) and ward (wards/*.nbt), each on its own, in rows.
"""
import gzip
import json
import re
import struct
from pathlib import Path

import nbtlib as nb

ROOT = Path(__file__).resolve().parent.parent
S = ROOT / 'src/main/resources/data/noctis/structure'
OUT = ROOT / 'run/retouch'
GAP = 28
ROW_WIDTH = 1900
Y0 = -60   # the flat world's ground is at -61: the lowest layer of every template stands on it


def size_of(path):
    """Read only the `size` tag of a gzipped structure NBT (nbtlib parses a whole template, which is slow for ~900 files)."""
    raw = gzip.decompress(Path(path).read_bytes())
    # root compound: type 10, name length + name, then tags. `size` is a list of 3 ints: tag 9, name 'size', item type 3, count 3.
    i = raw.find(b'\x09\x00\x04size\x03\x00\x00\x00\x03')
    if i < 0:
        return [int(v) for v in nb.load(path)['size']]
    return list(struct.unpack('>3i', raw[i + 12:i + 24]))


def dungeon(did):
    """Tiles of one dungeon with their offsets, from the files the generator wrote."""
    root_size = size_of(S / f'{did}.nbt')
    tiles = {}
    for p in sorted((S / 'dungeons' / did).glob('t*.nbt')):
        m = re.fullmatch(r't(\d+)_(\d+)_(\d+)\.nbt', p.name)
        if m:
            tiles[tuple(int(x) for x in m.groups())] = (p, size_of(p))
    nt = [max(k[i] for k in tiles) + 1 for i in range(3)]
    obs = [{} for _ in range(3)]   # observed tile size along each axis, by tile index
    for k, (_, sz) in tiles.items():
        for i in range(3):
            obs[i].setdefault(k[i], sz[i])
    ts = [max(obs[i].values()) for i in range(3)]
    mid = ((nt[0] - 1) / 2, (nt[2] - 1) / 2)
    cands = []
    for u in range(nt[0]):
        for w in range(nt[2]):
            k = (u, 0, w)
            if k in tiles:
                continue
            if all(obs[i].get(k[i], root_size[i]) == root_size[i] for i in range(3)):
                cands.append(k)
    if not cands:
        raise SystemExit(f'{did}: no slot for the root piece')
    start = min(cands, key=lambda k: (abs(k[0] - mid[0]) + abs(k[2] - mid[1]), k))
    for i in range(3):
        obs[i].setdefault(start[i], root_size[i])
    off = []
    for i in range(3):
        cum, o = 0, {}
        for k in range(max(nt[i], start[i] + 1)):
            o[k] = cum
            cum += obs[i].get(k, ts[i])
        off.append(o)
    pieces = [(f'dungeons/{did}/{p.stem}', p, sz, [off[0][k[0]], off[1][k[1]], off[2][k[2]]]) for k, (p, sz) in tiles.items()]
    pieces.append((did, S / f'{did}.nbt', root_size, [off[0][start[0]], off[1][start[1]], off[2][start[2]]]))
    total = [max(o[i] + sz[i] for _, _, sz, o in pieces) for i in range(3)]
    return pieces, total


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    dungeon_ids = sorted(p.name for p in (S / 'dungeons').iterdir() if p.is_dir())
    items = []   # (group, label, total size, [(res, file, size, rel offset)])
    for p in sorted(S.glob('*.nbt')):
        if p.stem in dungeon_ids:
            continue
        sz = size_of(p)
        items.append(('Structures', p.stem, sz, [(p.stem, p, sz, [0, 0, 0])]))
    for did in dungeon_ids:
        pieces, total = dungeon(did)
        items.append(('Dungeons', did, total, pieces))
    for sub, group in (('towns', 'Settlement pieces'), ('wards', 'Wards')):
        for p in sorted((S / sub).rglob('*.nbt')):
            sz = size_of(p)
            rel = p.relative_to(S).with_suffix('').as_posix()
            items.append((group, rel, sz, [(rel, p, sz, [0, 0, 0])]))
    placements, labels = [], []
    x = z = row_h = 0
    last_group = None
    for group, label, total, pieces in items:
        if group != last_group:   # a new group starts a new row, far from the last
            if last_group is not None:
                z += row_h + GAP * 3
            x, row_h, last_group = 0, 0, group
        if x and x + total[0] > ROW_WIDTH:
            x, z, row_h = 0, z + row_h + GAP, 0
        for res, path, sz, rel in pieces:
            placements.append(dict(res='noctis:' + res, file=path.relative_to(ROOT).as_posix(), x=x + rel[0], y=Y0 + rel[1], z=z + rel[2],
                                   sx=sz[0], sy=sz[1], sz=sz[2], group=group, label=label))
        labels.append(dict(label=label, group=group, x=x, y=Y0, z=z, sx=total[0], sy=total[1], sz=total[2]))
        x += total[0] + GAP
        row_h = max(row_h, total[2])
    # the hub is south of the first row (negative z); the rows run to positive z
    doc = dict(origin_y=Y0, hub=[0, Y0 + 1, -40], placements=placements, labels=labels)
    (OUT / 'layout.json').write_text(json.dumps(doc, indent=1), encoding='utf-8')
    lines = ['# Retouch map', '', 'Where every structure stands in the retouch world (`/tp @s x y z`; the labelled armour stand floats at the north-west corner).', '',
             '| Group | Structure | Corner x, y, z | Size |', '|---|---|---|---|']
    for lb in labels:
        lines.append(f"| {lb['group']} | `{lb['label']}` | {lb['x']}, {lb['y']}, {lb['z']} | {lb['sx']} x {lb['sy']} x {lb['sz']} |")
    (ROOT / 'docs/RETOUCH_MAP.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    xs = max(p['x'] + p['sx'] for p in placements)
    zs = max(p['z'] + p['sz'] for p in placements)
    print(f'{len(labels)} structures, {len(placements)} templates, area {xs} x {zs}')


if __name__ == '__main__':
    main()
