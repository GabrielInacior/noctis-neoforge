"""Read the retouch world back and write the hand edits into the structure templates.

    python tools/retouch_apply.py                    # report only: what changed, structure by structure
    python tools/retouch_apply.py --apply            # write the changes into src/main/resources/data/noctis/structure
    python tools/retouch_apply.py --apply --only vesper_town,black_cathedral
    python tools/retouch_apply.py --world run/saves/Noctis_Retouch

Close the game first (the region files must be saved). The edits are found by comparing the world with run/retouch/pristine, the
copy the scene made right after placing the templates, so what the placement itself did never counts as an edit. Each changed block
goes back to the template it came from at the same relative position (a block that the template did not list is added). Jigsaw
connectors, entities and the room variants of a dungeon (v/*.nbt) are never touched. Run `python tools/pane_fix.py` afterwards:
it closes any pane you moved.
"""
import argparse
import gzip
import io
import json
import struct
import sys
import zlib
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nbtlib as nb  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RUN = ROOT / 'run'
MIN_Y = -64


class Region:
    """One r.X.Z.mca file, read chunk by chunk."""

    def __init__(self, path):
        self.data = path.read_bytes() if path.exists() else b''
        self.cache = {}

    def chunk(self, cx, cz):
        key = (cx & 31, cz & 31)
        if key in self.cache:
            return self.cache[key]
        out = None
        if len(self.data) >= 8192:
            e = struct.unpack('>I', self.data[4 * (key[0] + key[1] * 32):4 * (key[0] + key[1] * 32) + 4])[0]
            off, cnt = e >> 8, e & 255
            if off and cnt:
                ln = struct.unpack('>I', self.data[off * 4096:off * 4096 + 4])[0]
                comp = self.data[off * 4096 + 4]
                raw = self.data[off * 4096 + 5:off * 4096 + 4 + ln]
                if comp == 2:
                    raw = zlib.decompress(raw)
                elif comp == 1:
                    raw = gzip.decompress(raw)
                elif comp == 4:
                    import lz4.block  # only if the world was saved with lz4 compression
                    raw = lz4.block.decompress(raw[4:], uncompressed_size=struct.unpack('>I', raw[:4])[0])
                out = self._parse(nb.File.parse(io.BytesIO(raw)))
        self.cache[key] = out
        return out

    @staticmethod
    def _parse(root):
        secs = {}
        for s in root.get('sections', []):
            bs = s.get('block_states')
            if bs is None:
                continue
            pal = []
            for c in bs['palette']:
                props = c.get('Properties')
                key = str(c['Name']) + ('|' + ','.join(f'{k}={v}' for k, v in sorted(props.items())) if props else '')
                pal.append(key)
            data = [int(v) & 0xFFFFFFFFFFFFFFFF for v in bs['data']] if 'data' in bs else None
            secs[int(s['Y'])] = (pal, data)
        bes = {}
        for be in root.get('block_entities', []):
            bes[(int(be['x']), int(be['y']), int(be['z']))] = be
        return secs, bes


class World:
    def __init__(self, region_dir):
        self.dir = Path(region_dir)
        self.regions = {}

    def region(self, rx, rz):
        if (rx, rz) not in self.regions:
            self.regions[(rx, rz)] = Region(self.dir / f'r.{rx}.{rz}.mca')
        return self.regions[(rx, rz)]

    def chunk(self, cx, cz):
        return self.region(cx >> 5, cz >> 5).chunk(cx, cz)

    def state(self, x, y, z):
        c = self.chunk(x >> 4, z >> 4)
        if c is None:
            return 'minecraft:air', None
        secs, bes = c
        sec = secs.get(y >> 4)
        if sec is None:
            return 'minecraft:air', None
        pal, data = sec
        if data is None or len(pal) == 1:
            key = pal[0]
        else:
            bits = max(4, (len(pal) - 1).bit_length())
            per = 64 // bits
            i = (((y & 15) << 8) | ((z & 15) << 4) | (x & 15))
            key = pal[(data[i // per] >> ((i % per) * bits)) & ((1 << bits) - 1)]
        return key, bes.get((x, y, z))


def be_key(be):
    if be is None:
        return ''
    d = {k: v for k, v in be.items() if k not in ('x', 'y', 'z')}
    return str(nb.Compound(d))


def changes(placement, now, old):
    ox, oy, oz = placement['x'], placement['y'], placement['z']
    out = []
    for y in range(oy, oy + placement['sy']):
        for z in range(oz, oz + placement['sz']):
            for x in range(ox, ox + placement['sx']):
                a, ba = now.state(x, y, z)
                b, bb = old.state(x, y, z)
                if a != b or be_key(ba) != be_key(bb):
                    out.append(((x - ox, y - oy, z - oz), a, ba))
    return out


def compound_of(key):
    name, _, props = key.partition('|')
    c = nb.Compound(Name=nb.String(name))
    if props:
        c['Properties'] = nb.Compound({k: nb.String(v) for k, v in (kv.split('=', 1) for kv in props.split(','))})
    return c


def apply(placement, edits):
    path = ROOT / placement['file']
    f = nb.load(path)
    pal = f['palette']
    names = [str(c['Name']) for c in pal]
    index = {}
    for i, c in enumerate(pal):
        props = c.get('Properties')
        k = str(c['Name']) + ('|' + ','.join(f'{a}={b}' for a, b in sorted(props.items())) if props else '')
        index.setdefault(k, i)
    by_pos = {tuple(int(v) for v in b['pos']): b for b in f['blocks']}
    done = skipped = 0
    for rel, key, be in edits:
        b = by_pos.get(rel)
        if b is not None and names[int(b['state'])] == 'minecraft:jigsaw':
            skipped += 1
            continue
        if b is None and key == 'minecraft:air':
            continue
        if key not in index:
            pal.append(compound_of(key))
            names.append(str(pal[-1]['Name']))
            index[key] = len(pal) - 1
        if b is None:
            b = nb.Compound(pos=nb.List[nb.Int]([nb.Int(v) for v in rel]), state=nb.Int(index[key]))
            f['blocks'].append(b)
            by_pos[rel] = b
        else:
            b['state'] = nb.Int(index[key])
        if be is not None:
            b['nbt'] = nb.Compound({k: v for k, v in be.items() if k not in ('x', 'y', 'z')})
        elif 'nbt' in b:
            del b['nbt']
        done += 1
    buf = io.BytesIO()
    f.write(buf)
    path.write_bytes(gzip.compress(buf.getvalue(), mtime=0))
    return done, skipped


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--world', default=str(RUN / 'saves/Noctis_Retouch'))
    ap.add_argument('--pristine', default=str(RUN / 'retouch/pristine/region'))
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--only', default='')
    a = ap.parse_args()
    layout = json.loads((RUN / 'retouch/layout.json').read_text(encoding='utf-8'))
    now, old = World(Path(a.world) / 'dimensions/minecraft/overworld/region'), World(a.pristine)
    only = {s for s in a.only.split(',') if s}
    per = defaultdict(list)
    total = 0
    for p in layout['placements']:
        if only and p['label'] not in only:
            continue
        ch = changes(p, now, old)
        if ch:
            per[p['label']].append((p, ch))
            total += len(ch)
    for label, rows in sorted(per.items()):
        n = sum(len(c) for _, c in rows)
        xs = [r[0] for _, c in rows for r in c]
        print(f'{label:34s} {n:6d} blocks changed in {len(rows)} template(s)')
        if a.apply:
            for p, c in rows:
                done, skipped = apply(p, c)
                print(f'    {p["file"]}: wrote {done}, kept {skipped} jigsaw connectors')
    print(f'{total} block changes in {len(per)} structures' + ('' if a.apply else '  (report only: pass --apply to write them)'))


if __name__ == '__main__':
    main()
