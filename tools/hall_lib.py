"""Voxel framework of the Hall of Oaths (docs/HALL.md): a world dictionary, rotated domain rooms, checks and export.

World coordinates: x east, z south, y relative to the hall floor (y = 0 is the floor block, a player stands at y = 1).
Block strings are "name" or "name[k=v,...]"; a name the mod has is read as noctis:, everything else as minecraft:.
In a Room, facing values F/B/L/R and axis values U/V are local (F = away from the door) and are turned into world ones.
"""
import gzip
import json
import math
import re
import struct
import zipfile
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / 'src/main/resources'
FLOOR = 64
MOD_BLOCKS = {p.stem for p in (RES / 'assets/noctis/blockstates').glob('*.json')}


def vanilla_states():
    """Blockstate names of the game jar, when one is around (validation only)."""
    for base in (ROOT, Path('C:/Project/Noctis')):
        for j in (base / 'build/moddev/artifacts').glob('minecraft-patched-26.1.2*-merged.jar'):
            with zipfile.ZipFile(j) as z:
                return {n.rsplit('/', 1)[1][:-5] for n in z.namelist() if n.startswith('assets/minecraft/blockstates/')}
    return set()


def game_ids():
    """Sound events and simple particle types of the game, read from the decompiled sources when they are around."""
    for base in (ROOT, Path('C:/Project/Noctis')):
        for j in (base / 'build/moddev/artifacts').glob('minecraft-patched-26.1.2*-sources.jar'):
            with zipfile.ZipFile(j) as z:
                snd = set(re.findall(r'"([a-z0-9_.]+)"', z.read('net/minecraft/sounds/SoundEvents.java').decode()))
                par = set(re.findall(r'SimpleParticleType \w+ = register\(\s*"([a-z0-9_]+)"', z.read('net/minecraft/core/particles/ParticleTypes.java').decode()))
                return snd, par
    return set(), set()


def split(s):
    if '[' not in s:
        return s, {}
    name, rest = s[:-1].split('[', 1)
    return name, dict(kv.split('=') for kv in rest.split(','))


def join(name, props):
    return name + ('[' + ','.join(f'{k}={v}' for k, v in sorted(props.items())) + ']' if props else '')


class World:
    def __init__(self):
        self.b = {}                 # (x, y, z) -> "ns:name[props]"
        self.used = set()
        self._cache = {}

    def norm(self, s):
        got = self._cache.get(s)
        if got is None:
            name, props = split(s)
            if ':' not in name:
                name = ('noctis:' if name in MOD_BLOCKS else 'minecraft:') + name
            if name.endswith('_leaves') and name.startswith('minecraft:'):
                props.setdefault('persistent', 'true')
            got = self._cache[s] = join(name, props)
        return got

    def set(self, x, y, z, s):
        if s is None:
            return
        if s == 'air':
            self.b.pop((x, y, z), None)
            return
        self.b[(x, y, z)] = self.norm(s)

    def get(self, x, y, z):
        return self.b.get((x, y, z))

    def has(self, x, y, z):
        return (x, y, z) in self.b

    def fill(self, x0, y0, z0, x1, y1, z1, s):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for y in range(min(y0, y1), max(y0, y1) + 1):
                for z in range(min(z0, z1), max(z0, z1) + 1):
                    self.set(x, y, z, s(x, y, z) if callable(s) else s)


class Room:
    """A rectangle with its own axes: u runs from the door (0) toward the far wall, v across (right is positive)."""

    DIR = {(0, -1): 'north', (1, 0): 'east', (0, 1): 'south', (-1, 0): 'west'}

    def __init__(self, world, ox, oz, fwd):
        self.w, self.ox, self.oz = world, ox, oz
        self.f = fwd
        self.r = (-fwd[1], fwd[0])
        self.dirs = {'F': self.DIR[fwd], 'B': self.DIR[(-fwd[0], -fwd[1])], 'R': self.DIR[self.r], 'L': self.DIR[(-self.r[0], -self.r[1])]}

    def xz(self, u, v):
        return self.ox + self.f[0] * u + self.r[0] * v, self.oz + self.f[1] * u + self.r[1] * v

    def pos(self, u, v, y):
        x, z = self.xz(u, v)
        return [x, y, z]

    def turn(self, s):
        if s is None or '[' not in s:
            return s
        name, props = split(s)
        out = {}
        for k, val in props.items():
            if k == 'facing' and val in self.dirs:
                val = self.dirs[val]
            elif k == 'axis' and val in 'UV':
                along = self.f if val == 'U' else self.r
                val = 'x' if along[0] else 'z'
            if k in ('F', 'B', 'L', 'R'):
                k = self.dirs[k]
            out[k] = val
        return join(name, out)

    def set(self, u, v, y, s):
        x, z = self.xz(u, v)
        self.w.set(x, y, z, self.turn(s))

    def get(self, u, v, y):
        x, z = self.xz(u, v)
        return self.w.get(x, y, z)

    def has(self, u, v, y):
        x, z = self.xz(u, v)
        return self.w.has(x, y, z)

    def fill(self, u0, v0, y0, u1, v1, y1, s):
        for u in range(min(u0, u1), max(u0, u1) + 1):
            for v in range(min(v0, v1), max(v0, v1) + 1):
                for y in range(min(y0, y1), max(y0, y1) + 1):
                    self.set(u, v, y, s(u, v, y) if callable(s) else s)

    # multiblock props
    def tall(self, u, v, y, name, facing, extra=''):
        self.set(u, v, y, f'{name}[facing={facing},half=lower{extra}]')
        self.set(u, v, y + 1, f'{name}[facing={facing},half=upper{extra}]')

    def bed(self, u, v, y, name, facing):
        """A two-long prop (coffin, bed): foot at (u, v), head one step toward facing."""
        du, dv = {'F': (1, 0), 'B': (-1, 0), 'R': (0, 1), 'L': (0, -1)}[facing]
        extra = ',occupied=false'
        self.set(u, v, y, f'{name}[facing={facing},part=foot{extra}]')
        self.set(u + du, v + dv, y, f'{name}[facing={facing},part=head{extra}]')


# --------------------------------------------------------------------------- noise

def h(*a):
    """Deterministic hash of integers to [0, 1)."""
    n = 2166136261
    for v in a:
        n = ((n ^ (v & 0xffffffff)) * 16777619) & 0xffffffff
    n ^= n >> 13
    n = (n * 1274126177) & 0xffffffff
    return (n ^ (n >> 16)) / 4294967296.0


def pick(seq, *a):
    return seq[int(h(*a) * len(seq))]


def noise(x, z, scale, seed=0):
    fx, fz = x / scale, z / scale
    ix, iz = math.floor(fx), math.floor(fz)
    tx, tz = fx - ix, fz - iz
    tx, tz = tx * tx * (3 - 2 * tx), tz * tz * (3 - 2 * tz)
    a, b = h(ix, iz, seed), h(ix + 1, iz, seed)
    c, d = h(ix, iz + 1, seed), h(ix + 1, iz + 1, seed)
    return (a + (b - a) * tx) * (1 - tz) + (c + (d - c) * tx) * tz


# --------------------------------------------------------------------------- collision and light

FREE = ('_carpet', 'carpet', '_rug', '_banner', '_candle', 'candle', '_sign', '_button', '_pressure_plate', 'torch', 'vine', 'vines', '_vines_plant',
        'glow_lichen', 'short_grass', 'fern', 'flower', 'dead_bush', 'sapling', 'mushroom', 'roots', 'cobweb', 'petals', 'lantern_string', 'blossom',
        'poppy', 'dandelion', 'orchid', 'allium', 'tulip', 'bluet', 'daisy', 'cornflower', 'lily_of_the_valley', 'wither_rose', 'short_dry_grass', 'wildflowers',
        'leaf_litter', 'bush', 'nether_sprouts', 'firefly_bush', 'moss_carpet', 'pale_hanging_moss', '_runner', 'light', 'lily_pad', 'blood_splatter',
        'blood_drip', 'scattered_bones', 'candle_cake', 'redstone_wire', 'tripwire')


def base(s):
    return split(s)[0].split(':', 1)[1]


def is_free(s):
    """True when a body walks through the block."""
    n = base(s)
    if n.startswith('potted_') or n == 'flower_pot' or n.endswith('mushroom_block') or n in ('moss_block', 'pale_moss_block', 'flowering_azalea', 'azalea'):
        return False
    if n in ('light',):
        return True
    return any(n == f or (f.startswith('_') and n.endswith(f)) for f in FREE) or n.endswith('_candle') or n.endswith('_carpet') or n.endswith('vines')


def is_fluid(s):
    return base(s) in ('water', 'lava', 'blood')


def is_floor(s):
    """A body can stand on top of it."""
    if s is None or is_free(s) or is_fluid(s):
        return False
    n = base(s)
    if n.endswith(('_fence', '_wall', '_pane', '_bars', '_chain', 'chain', '_door', '_fence_gate')) or n.endswith('lantern') and n != 'sea_lantern' and n != 'jack_o_lantern':
        return False
    if any(k in n for k in ('candelabra', 'brazier', 'sconce', 'armchair', 'chandelier', 'skull', '_head', 'end_rod', 'campfire', 'lightning_rod', 'cauldron_fire')):
        return False
    return True


def is_half(s):
    n, p = split(s)
    n = n.split(':')[1]
    return n.endswith('_stairs') and p.get('half', 'bottom') == 'bottom' or n.endswith('_slab') and p.get('type', 'bottom') == 'bottom'


def walk(w, start):
    """Strict on-foot flood from a standing cell: one step, up one with head room (jump), down at most two."""
    def passable(c):
        s = w.get(*c)
        return s is None or is_free(s)

    def standable(x, y, z):
        s = w.get(x, y, z)
        if s is not None and is_half(s):                # stand inside a slab or stair cell, on its lower half
            return passable((x, y + 1, z)) and passable((x, y + 2, z))
        if not (passable((x, y, z)) and passable((x, y + 1, z))):
            return False
        below = w.get(x, y - 1, z)
        return is_floor(below)

    seen = {start}
    q = deque([start])
    while q:
        x, y, z = q.popleft()
        here_half = (s := w.get(x, y, z)) is not None and is_half(s)
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for dy in (0, 1, -1, -2):
                c = (x + dx, y + dy, z + dz)
                if c in seen or not standable(*c):
                    continue
                if dy == 1 and not (passable((x, y + 2, z)) or here_half and passable((x, y + 1, z))):
                    continue
                if dy < 0 and not passable((x + dx, y + 1, z + dz)):
                    continue
                seen.add(c)
                q.append(c)
    return seen


EMIT = {'sea_lantern': 15, 'glowstone': 15, 'ochre_froglight': 15, 'verdant_froglight': 15, 'pearlescent_froglight': 15, 'shroomlight': 15,
        'lantern': 15, 'soul_lantern': 10, 'campfire': 15, 'soul_campfire': 10, 'fire': 15, 'soul_fire': 10, 'lava': 15, 'jack_o_lantern': 15,
        'end_rod': 14, 'redstone_lamp': 0, 'crying_obsidian': 10, 'magma_block': 3, 'torch': 14, 'wall_torch': 14, 'soul_torch': 10, 'soul_wall_torch': 10,
        'amethyst_cluster': 5, 'cave_vines': 14, 'cave_vines_plant': 14, 'glow_lichen': 7, 'respawn_anchor': 0, 'copper_bulb': 15, 'beacon': 15,
        'enchanting_table': 7, 'brewing_stand': 1, 'conduit': 15}


def emission(s):
    n, p = split(s)
    ns, n = n.split(':')
    if n == 'light':
        return int(p.get('level', 15))
    if n.endswith('candle'):
        return 3 * int(p.get('candles', 1)) if p.get('lit') == 'true' else 0
    if n in ('campfire', 'soul_campfire') and p.get('lit') == 'false':
        return 0
    if n.startswith('cave_vines') and p.get('berries') != 'true':
        return 0
    if n in EMIT:
        return EMIT[n]
    if ns == 'noctis':
        if p.get('lit') == 'false':
            return 0
        if any(k in n for k in ('chandelier', 'brazier', 'lantern', 'sconce', 'lamp', 'torch', 'fireplace', 'hearth', 'candelabra', 'candles', 'votives', 'glow', 'crystal', 'oath_altar', 'return_stone', 'candle')):
            return 12
    return 0


def opaque(s):
    if s is None:
        return False
    n = base(s)
    return not (is_free(s) or is_fluid(s) or 'glass' in n or 'leaves' in n or n.endswith(('_slab', '_stairs', '_fence', '_wall', '_pane', '_bars', 'chain')) or 'lantern' in n or 'chandelier' in n)


def light(w):
    """Block light of every cell, by the game's flood rule (approximate opacity)."""
    lv = {}
    q = deque()
    for p, s in w.b.items():
        e = emission(s)
        if e:
            lv[p] = e
            q.append(p)
    while q:
        x, y, z = p = q.popleft()
        e = lv[p] - 1
        if e <= 0:
            continue
        for c in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
            if lv.get(c, 0) < e and not opaque(w.b.get(c)):
                lv[c] = e
                q.append(c)
    return lv


def floating(w):
    """Connected components (26 neighbours) of solid blocks that do not reach the floor slab."""
    todo = {p for p, s in w.b.items() if base(s) not in ('light',) and not is_fluid(s)}
    root = next(p for p in ((0, 0, 0), (0, 0, 1), (1, 0, 0)) if p in todo)

    def flood(start):
        todo.discard(start)
        comp = [start]
        q = deque(comp)
        while q:
            x, y, z = q.popleft()
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for dz in (-1, 0, 1):
                        c = (x + dx, y + dy, z + dz)
                        if c in todo:
                            todo.discard(c)
                            comp.append(c)
                            q.append(c)
        return comp

    flood(root)
    out = []
    while todo:
        out.append(flood(next(iter(todo))))
    return out


# --------------------------------------------------------------------------- export

def _s(t):
    b = t.encode()
    return struct.pack('>H', len(b)) + b


def _named(tag, name, payload):
    return bytes([tag]) + _s(name) + payload


def _ints(vals):
    return bytes([3]) + struct.pack('>i', len(vals)) + b''.join(struct.pack('>i', v) for v in vals)


def nbt_structure(size, palette, blocks, version):
    pal = []
    for s in palette:
        name, props = split(s)
        entry = _named(8, 'Name', _s(name))
        if props:
            entry += _named(10, 'Properties', b''.join(_named(8, k, _s(v)) for k, v in sorted(props.items())) + b'\0')
        pal.append(entry + b'\0')
    items = [_named(9, 'pos', _ints(p)) + _named(3, 'state', struct.pack('>i', i)) + b'\0' for p, i in blocks]
    body = (_named(3, 'DataVersion', struct.pack('>i', version))
            + _named(9, 'size', _ints(size))
            + _named(9, 'palette', bytes([10]) + struct.pack('>i', len(pal)) + b''.join(pal))
            + _named(9, 'blocks', bytes([10]) + struct.pack('>i', len(items)) + b''.join(items))
            + _named(9, 'entities', bytes([0]) + struct.pack('>i', 0)))
    return bytes([10]) + _s('') + body + b'\0'


CONNECT = ('_fence', '_pane', 'iron_bars', '_wall')


def connect(w):
    """Fences, panes, bars and walls are written already joined: the templates are placed without shape updates."""
    def kind(s):
        n = base(s)
        return n if n.endswith(CONNECT) or n == 'iron_bars' else None

    for p, s in list(w.b.items()):
        n = kind(s)
        if not n:
            continue
        name, props = split(s)
        x, y, z = p
        wall = n.endswith('_wall')
        for face, (dx, dz) in (('north', (0, -1)), ('south', (0, 1)), ('east', (1, 0)), ('west', (-1, 0))):
            o = w.b.get((x + dx, y, z + dz))
            joined = o is not None and (kind(o) is not None or opaque(o))
            props[face] = ('low' if joined else 'none') if wall else ('true' if joined else 'false')
        if wall:
            straight = (props['north'], props['south'], props['east'], props['west']) in (('low', 'low', 'none', 'none'), ('none', 'none', 'low', 'low'))
            props['up'] = 'false' if straight and not w.b.get((x, y + 1, z)) else 'true'
        w.b[p] = join(name, props)


def export(w, folder, tile=16, version=4786):
    """One template per (tile x tile) column. Returns [(name, x, y, z, blocks)] with world offsets, the arrival side first."""
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob('*.nbt'):
        old.unlink()
    cols = {}
    for p, s in w.b.items():
        cols.setdefault((p[0] // tile, p[2] // tile), []).append((p, s))
    out = []
    for (tx, tz), cells in sorted(cols.items(), key=lambda kv: (-kv[0][1], abs(kv[0][0]))):
        lo = [min(p[i] for p, _ in cells) for i in range(3)]
        hi = [max(p[i] for p, _ in cells) for i in range(3)]
        cells.sort(key=lambda c: (c[0][1], c[0][2], c[0][0]))
        palette = sorted({s for _, s in cells})
        index = {s: i for i, s in enumerate(palette)}
        blocks = [((p[0] - lo[0], p[1] - lo[1], p[2] - lo[2]), index[s]) for p, s in cells]
        name = f'p{tx - min(k[0] for k in cols)}_{tz - min(k[1] for k in cols)}'
        data = nbt_structure([hi[i] - lo[i] + 1 for i in range(3)], palette, blocks, version)
        (folder / f'{name}.nbt').write_bytes(gzip.compress(data, mtime=0))
        out.append((name, lo[0], lo[1], lo[2], len(cells)))
    return out


# --------------------------------------------------------------------------- offline preview

def colours():
    j = json.loads((ROOT / 'tools/atlas_blockcolors.json').read_text())
    rgb, blocks = j['rgb'], j['blocks']

    def of(s):
        n = split(s)[0]
        ns, b = n.split(':')
        i = blocks.get(b if ns == 'minecraft' else n, blocks.get(b))
        if i is None:
            return (120, 90, 140)
        c = rgb[i]
        return ((c >> 16) & 255, (c >> 8) & 255, c & 255)

    return of


def render(w, path, cut=None, scale=3):
    """Top view (height shaded), cells above y = cut removed."""
    from PIL import Image
    col = colours()
    top = {}
    for (x, y, z), s in w.b.items():
        if cut is not None and y > cut or base(s) == 'light':
            continue
        if (x, z) not in top or y > top[(x, z)][0]:
            top[(x, z)] = (y, s)
    xs = [p[0] for p in top]
    zs = [p[1] for p in top]
    img = Image.new('RGB', (max(xs) - min(xs) + 1, max(zs) - min(zs) + 1), (10, 8, 20))
    for (x, z), (y, s) in top.items():
        k = max(.45, min(1.45, .8 + y * .028))
        img.putpixel((x - min(xs), z - min(zs)), tuple(min(255, int(c * k)) for c in col(s)))
    img.resize((img.width * scale, img.height * scale), Image.NEAREST).save(path)
