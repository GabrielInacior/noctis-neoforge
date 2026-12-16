"""Fast read-only loader for structure templates (nbtlib is far too slow for ~900 files).

    size, palette, blocks = sgrid.load(path)
    palette: list of (name, props dict)         blocks: {(x, y, z): state index}
"""
import gzip
import struct

_FMT = {1: 'b', 2: '>h', 3: '>i', 4: '>q', 5: '>f', 6: '>d'}


class _R:
    def __init__(self, b):
        self.b, self.i = b, 0

    def u8(self):
        v = self.b[self.i]
        self.i += 1
        return v

    def take(self, fmt):
        n = struct.calcsize(fmt)
        v = struct.unpack_from(fmt, self.b, self.i)[0]
        self.i += n
        return v

    def string(self):
        n = self.take('>H')
        s = self.b[self.i:self.i + n].decode('utf-8', 'replace')
        self.i += n
        return s

    def payload(self, t):
        if t in _FMT:
            return self.take(_FMT[t])
        if t == 8:
            return self.string()
        if t == 7:
            n = self.take('>i'); v = self.b[self.i:self.i + n]; self.i += n; return v
        if t == 11:
            n = self.take('>i'); v = struct.unpack_from(f'>{n}i', self.b, self.i); self.i += 4 * n; return list(v)
        if t == 12:
            n = self.take('>i'); v = struct.unpack_from(f'>{n}q', self.b, self.i); self.i += 8 * n; return list(v)
        if t == 9:
            it = self.u8(); n = self.take('>i')
            return [self.payload(it) for _ in range(n)]
        if t == 10:
            out = {}
            while True:
                tt = self.u8()
                if tt == 0:
                    return out
                k = self.string()
                out[k] = self.payload(tt)
        raise ValueError(t)


def parse(raw):
    r = _R(raw)
    assert r.u8() == 10
    r.string()
    return r.payload(10)


def load(path, entities=False):
    root = parse(gzip.decompress(open(path, 'rb').read()))
    size = tuple(root['size'])
    pal = [(c['Name'], c.get('Properties', {})) for c in root['palette']]
    blocks = {tuple(b['pos']): b['state'] for b in root['blocks']}
    if entities:
        return size, pal, blocks, root
    return size, pal, blocks
