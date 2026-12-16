"""Bloodline structures for Noctis 0.3: Overworld, Nether, End and Gehena.

Every structure is a single jigsaw piece built procedurally from an architectural kit (rooms,
gables, spires, domes, lancet windows, spiral stairs, arenas, altars). Run from the repo root:
    python tools/structures.py            build all, write data, render review sheets
    python tools/structures.py vesper_manor strigoi_crypt   build only these (still writes data)
Outputs: data/noctis/structure/<id>.nbt, worldgen/structure|template_pool|structure_set/<id>.json,
tags/worldgen/biome/has_structure/<id>.json, loot_table/chests/<id>.json, review renders in the
scratchpad and gallery sheets in docs/gallery.
"""
import math, random, json, sys, os, io, zipfile
import tempfile
from pathlib import Path
from nbtlib import Compound, List, Int, Double, Byte, String, File, Short
from PIL import Image, ImageDraw, ImageFont, ImageChops
sys.path.insert(0, str(Path(__file__).resolve().parent))
import palette

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / 'src/main/resources'
D = RES / 'data/noctis'
W = D / 'worldgen'
SCRATCH = Path(os.environ.get('NOCTIS_SCRATCH', str(Path(tempfile.gettempdir()) / 'noctis-scratch' / 'structures')))
GAL = ROOT / 'docs/gallery'
SCRATCH2 = Path(os.environ.get('NOCTIS_SCRATCH2', str(Path(tempfile.gettempdir()) / 'noctis-scratch' / 'structures2')))


def put_json(p, v):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(v, indent=2), encoding='utf8')


def n(k):
    return 'noctis:' + k


# ---------------------------------------------------------------- block-state helpers
def st(name, **props):
    if not props:
        return name
    return name + '|' + ','.join(f'{k}={str(v).lower()}' for k, v in props.items())


STAIR_BASE = {}


def stairs(base, facing, half='bottom'):
    return st(base + '_stairs', facing=facing, half=half)


def slab(base, kind='bottom'):
    return st(base + '_slab', type=kind)


def prop(name, facing='north'):
    return st(n(name), facing=facing)


OPP = {'north': 'south', 'south': 'north', 'east': 'west', 'west': 'east'}
DIRS = {'north': (0, -1), 'south': (0, 1), 'east': (1, 0), 'west': (-1, 0)}


def lantern(hanging=False, soul=False):
    return st('soul_lantern' if soul else 'lantern', hanging=hanging)


def candle(color='', count=3, lit=False):
    return st((color + '_' if color else '') + 'candle', candles=count, lit=lit)


def leaves(kind):
    if ':' in kind:
        return st(kind, persistent=True)
    return st(kind + '_leaves', persistent=True)


def door(mat, facing, half, hinge='left'):
    return st(mat + '_door', facing=facing, half=half, hinge=hinge, open=False)


# ---------------------------------------------------------------- template
class T:
    def __init__(s, id, sx, sy, sz, G=0, seed=1):
        s.id = id
        s.sx, s.sy, s.sz = sx, sy, sz
        s.G = G
        s.b = {}
        s.tiles = {}
        s.ent = []
        s.skirt = set()
        s.r = random.Random(seed)
        s.lairs = []
        s.trim = 'polished_blackstone_brick'   # stair base for sills, hoods and arch shoulders
        s.jamb = None                          # window reveal block (None: plain)
        s.mull = None                          # mullion for triple windows

    def ok(s, x, y, z):
        return 0 <= x < s.sx and 0 <= y < s.sy and 0 <= z < s.sz

    def put(s, x, y, z, k):
        if k is None or not s.ok(x, y, z):
            return
        if callable(k):
            k = k(x, y, z)
            if k is None:
                return
        elif isinstance(k, (list, tuple)):
            k = s.r.choice(k)
        s.b[(x, y, z)] = k
        s.tiles.pop((x, y, z), None)
        s.skirt.discard((x, y, z))

    def soft(s, x, y, z, k):
        """Place only into empty or air or skirt cells."""
        cur = s.b.get((x, y, z))
        if cur is None or cur == 'air' or (x, y, z) in s.skirt:
            s.put(x, y, z, k)

    def at(s, x, y, z):
        return s.b.get((x, y, z))

    def fill(s, x1, y1, z1, x2, y2, z2, k):
        for x in range(min(x1, x2), max(x1, x2) + 1):
            for z in range(min(z1, z2), max(z1, z2) + 1):
                for y in range(min(y1, y2), max(y1, y2) + 1):
                    s.put(x, y, z, k)

    def air(s, x1, y1, z1, x2, y2, z2):
        s.fill(x1, y1, z1, x2, y2, z2, 'air')

    def walls(s, x1, y1, z1, x2, y2, z2, k):
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                if x in (x1, x2) or z in (z1, z2):
                    for y in range(y1, y2 + 1):
                        s.put(x, y, z, k)

    def room(s, x1, y1, z1, x2, y2, z2, wall, floor=None, ceil=None):
        s.air(x1 + 1, y1 + 1, z1 + 1, x2 - 1, y2 - 1, z2 - 1)
        s.walls(x1, y1, z1, x2, y2, z2, wall)
        s.fill(x1, y1, z1, x2, y1, z2, floor or wall)
        if ceil is not False:
            s.fill(x1, y2, z1, x2, y2, z2, ceil or wall)

    def disk(s, cx, y, cz, r, k, r0=-1.0):
        R = int(math.ceil(r)) + 1
        for x in range(cx - R, cx + R + 1):
            for z in range(cz - R, cz + R + 1):
                d = math.hypot(x - cx, z - cz)
                if r0 < d <= r + .01:
                    s.put(x, y, z, k)

    def ring(s, cx, y, cz, r, k, w=1.0):
        s.disk(cx, y, cz, r, k, r - w)

    def cyl(s, cx, y1, cz, y2, r, k, w=1.0):
        for y in range(y1, y2 + 1):
            s.ring(cx, y, cz, r, k, w)

    # entities ---------------------------------------------------------
    def stand(s, x, y, z, tags):
        nbt = Compound(id=String('minecraft:armor_stand'), Invisible=Byte(1), Marker=Byte(1), Invulnerable=Byte(1),
                       NoGravity=Byte(1), Tags=List[String]([String(t) for t in tags]))
        s.ent.append(Compound(pos=List[Double]([x + .5, float(y), z + .5]), blockPos=List[Int]([x, y, z]), nbt=nbt))

    def post(s, x, y, z, clan='dawn'):
        s.stand(x, y, z, ['noctis_post'] + ([clan] if clan in ('vesper', 'fang') else []))

    def lair(s, x, y, z, kind):
        s.stand(x, y, z, ['noctis_lair', f'noctis_lair_{kind}'])
        s.lairs.append((kind, x, y, z))

    def chest(s, x, y, z, table, facing='north', barrel=False):
        LOOT_USED.setdefault(table, s.id)
        if barrel:
            s.put(x, y, z, st('barrel', facing='up'))
            s.tiles[(x, y, z)] = Compound(id=String('minecraft:barrel'), LootTable=String(n('chests/' + table)))
        else:
            s.put(x, y, z, st('chest', facing=facing, type='single'))
            s.tiles[(x, y, z)] = Compound(id=String('minecraft:chest'), LootTable=String(n('chests/' + table)))

    def spawner(s, x, y, z, mob):
        s.put(x, y, z, 'spawner')
        s.tiles[(x, y, z)] = Compound(id=String('minecraft:mob_spawner'),
                                      SpawnData=Compound(entity=Compound(id=String('minecraft:' + mob))),
                                      Delay=Int(20))

    # ground ----------------------------------------------------------
    def terrain(s, top='grass_block', sub='dirt', deep='stone', clear=12, mask=None):
        """Foundation skirt below the ground layer and an air clearance above it."""
        G = s.G
        for x in range(s.sx):
            for z in range(s.sz):
                if mask and not mask(x, z):
                    continue
                for y in range(G):
                    if (x, y, z) not in s.b:
                        s.b[(x, y, z)] = deep if y < G - 3 else sub
                        s.skirt.add((x, y, z))
                if (x, G, z) not in s.b:
                    s.put(x, G, z, top)
                for y in range(G + 1, min(s.sy, G + 1 + clear)):
                    if (x, y, z) not in s.b:
                        s.b[(x, y, z)] = 'air'

    # roofs -------------------------------------------------------------
    def gable(s, x1, z1, x2, z2, y0, axis, mat, core, p=1, oh=1, end=None, endwin=None, ridge=None, finial=None, eave=True, mix=None,
              line=None, vane=False):
        """Roof over the rectangle with the ridge along axis ('x' or 'z'); p is rise per step.
        eave: corbel brackets under the overhang; finial: block stacked on both ridge ends; mix: [(stair base, weight)].
        line: bloodline whose rooftop.py family builds the roof (shingle stairs, curved eave stairs with brackets, ridge cap and
        ridge ends); vane: a weathervane on the middle of the ridge."""
        if line:
            return s.gable_line(x1, z1, x2, z2, y0, axis, line, p, oh, end, endwin, eave, vane)
        if axis == 'x':
            a1, a2, b1, b2 = z1 - oh, z2 + oh, x1 - oh, x2 + oh
            lo, hi = 'south', 'north'
        else:
            a1, a2, b1, b2 = x1 - oh, x2 + oh, z1 - oh, z2 + oh
            lo, hi = 'east', 'west'
        top_y = 0
        pick = (lambda: s.r.choices([m for m, _ in mix], [w for _, w in mix])[0]) if mix else (lambda: mat)
        for a in range(a1, a2 + 1):
            d = min(a - a1, a2 - a)
            top = y0 + d * p
            top_y = max(top_y, top)
            face = lo if a - a1 < a2 - a else hi if a - a1 > a2 - a else None
            for b in range(b1, b2 + 1):
                X, Z = (b, a) if axis == 'x' else (a, b)
                if face:
                    s.put(X, top, Z, stairs(pick(), face))
                    edge = b in (b1, b2)
                    for y in range(top - p + 1 if d else top, top):
                        s.put(X, y, Z, core)
                    if d and not edge:
                        s.put(X, top - p, Z, stairs(mat, OPP[face], 'top')) if p == 1 else None
                    if edge and d:
                        # verge: upside-down stair under the barge so the gable edge reads as a thick board
                        s.soft(X, top - 1, Z, stairs(mat, OPP[face], 'top'))
                    if d == 0 and eave and not edge and (b - b1) % 2 == 0:
                        s.soft(X, top - 1, Z, stairs(mat, face, 'top'))
                else:
                    s.put(X, top, Z, core)
                    s.put(X, top + 1, Z, ridge or slab(mat))
                    for y in range(top - p + 1, top):
                        s.put(X, y, Z, core)
            if a2 - a1 + 1 > 0 and (a2 - a1) % 2 == 1 and d == (a2 - a1) // 2:
                for b in range(b1, b2 + 1):
                    X, Z = (b, a) if axis == 'x' else (a, b)
                    s.put(X, top + 1, Z, ridge or slab(mat))
        if finial:
            mid = (a1 + a2) // 2
            for b in (b1, b2):
                X, Z = (b, mid) if axis == 'x' else (mid, b)
                fin = finial if isinstance(finial, (list, tuple)) else [finial]
                for i, k in enumerate(fin):
                    s.put(X, top_y + 1 + i, Z, k)
                if (a2 - a1) % 2 == 1:
                    X, Z = (b, mid + 1) if axis == 'x' else (mid + 1, b)
                    s.put(X, top_y + 1, Z, fin[0])
        if end:
            for a in range(a1 + oh, a2 - oh + 1):
                d = min(a - a1, a2 - a)
                top = y0 + d * p
                for b in ((x1, x2) if axis == 'x' else (z1, z2)):
                    for y in range(y0, top):
                        X, Z = (b, a) if axis == 'x' else (a, b)
                        s.put(X, y, Z, end)
            if endwin:
                mid = (a1 + a2) // 2
                peak = y0 + ((a2 - a1) // 2) * p
                for b in ((x1, x2) if axis == 'x' else (z1, z2)):
                    for y in range(y0 + 1, max(y0 + 2, peak - 2)):
                        for a in ([mid] if (a2 - a1) % 2 == 0 else [mid, mid + 1]):
                            X, Z = (b, a) if axis == 'x' else (a, b)
                            s.put(X, y, Z, endwin)
        return top_y

    def gable_line(s, x1, z1, x2, z2, y0, axis, line, p, oh, end, endwin, eave, vane):
        """Gable roof from the rooftop family: layered pitch, curved eave stairs on the lowest course, carved brackets under
        the overhang, a verge of upside-down stairs, a crest along the ridge with up-swept ends and an optional weathervane."""
        sh = n(line + '_shingle')
        core = sh
        if axis == 'x':
            a1, a2, b1, b2 = z1 - oh, z2 + oh, x1 - oh, x2 + oh
            lo, hi, out_lo, out_hi, rid = 'south', 'north', 'north', 'south', 'north'
        else:
            a1, a2, b1, b2 = x1 - oh, x2 + oh, z1 - oh, z2 + oh
            lo, hi, out_lo, out_hi, rid = 'east', 'west', 'west', 'east', 'east'
        ends = ('west', 'east') if axis == 'x' else ('north', 'south')
        top_y = 0
        def at(a, b, y, k, soft=False):
            X, Z = (b, a) if axis == 'x' else (a, b)
            (s.soft if soft else s.put)(X, y, Z, k)
        wide = (a2 - a1) % 2 == 1
        for a in range(a1, a2 + 1):
            d = min(a - a1, a2 - a)
            top = y0 + d * p
            top_y = max(top_y, top)
            face = lo if a - a1 < a2 - a else hi if a - a1 > a2 - a else None
            for b in range(b1, b2 + 1):
                edge = b in (b1, b2)
                if face:
                    kind = '_eave_stairs' if d == 0 else '_shingle_stairs'
                    at(a, b, top, st(n(line + kind), facing=face, half='bottom'))
                    for y in range(top - p + 1 if d else top, top):
                        at(a, b, y, core)
                    if d and not edge and p == 1:
                        at(a, b, top - p, st(n(line + '_shingle_stairs'), facing=OPP[face], half='top'))
                    if edge and d:
                        at(a, b, top - 1, st(n(line + '_shingle_stairs'), facing=OPP[face], half='top'), True)
                    if d == 0 and eave and not edge:
                        under = st(n(line + '_shingle_stairs'), facing=face, half='top') if (b - b1) % 2 == 0 else \
                            st(n(line + '_eave_bracket'), facing=out_lo if face == lo else out_hi)
                        at(a, b, top - 1, under, True)
                else:
                    at(a, b, top, core)
                    for y in range(top - p + 1, top):
                        at(a, b, y, core)
                    if not wide:
                        at(a, b, top + 1, st(n(line + '_ridge_cap'), facing=rid))
                    else:
                        at(a, b, top + 1, st(n(line + '_ridge_half'), facing=out_lo))
            if wide and d == (a2 - a1) // 2:
                for b in range(b1, b2 + 1):
                    at(a, b, top + 1, st(n(line + '_ridge_half'), facing=out_hi))
        mid = (a1 + a2) // 2
        if not wide:
            for b, outw in ((b1, ends[0]), (b2, ends[1])):
                at(mid, b, top_y + 1, st(n(line + '_ridge_end'), facing=outw))
            if vane and b2 - b1 >= 8:
                at(mid, (b1 + b2) // 2, top_y + 2, st(n(line + '_weathervane'), facing=rid))
        if end:
            for a in range(a1 + oh, a2 - oh + 1):
                d = min(a - a1, a2 - a)
                top = y0 + d * p
                for b in ((x1, x2) if axis == 'x' else (z1, z2)):
                    for y in range(y0, top):
                        at(a, b, y, end)
            if endwin:
                peak = y0 + ((a2 - a1) // 2) * p
                for b in ((x1, x2) if axis == 'x' else (z1, z2)):
                    for y in range(y0 + 1, max(y0 + 2, peak - 2)):
                        for a in ([mid] if not wide else [mid, mid + 1]):
                            at(a, b, y, endwin)
        return top_y

    def hip_line(s, x1, z1, x2, z2, y0, line, p, oh, eave):
        """Hip roof from the rooftop family: curved eave stairs and brackets on the lowest ring, ridge cap with up-swept ends,
        a finial on a pyramid apex."""
        sh = n(line + '_shingle')
        x1 -= oh; z1 -= oh; x2 += oh; z2 += oh
        d = 0
        top_ring = None
        while x1 <= x2 and z1 <= z2:
            y = y0 + d * p
            for x in range(x1, x2 + 1):
                for z in range(z1, z2 + 1):
                    if x in (x1, x2) or z in (z1, z2):
                        if x1 == x2 or z1 == z2:
                            top_ring = (x1, z1, x2, z2, y)
                            s.put(x, y, z, sh)
                            continue
                        f = 'south' if z == z1 else 'north' if z == z2 else 'east' if x == x1 else 'west'
                        kind = n(line + ('_eave_stairs' if d == 0 else '_shingle_stairs'))
                        if (x in (x1, x2)) and (z in (z1, z2)):
                            f = {(x1, z1): 'east', (x2, z1): 'south', (x2, z2): 'west', (x1, z2): 'north'}[(x, z)]
                            s.put(x, y, z, st(kind, facing=f, half='bottom', shape='outer_right'))
                        else:
                            s.put(x, y, z, st(kind, facing=f, half='bottom'))
                            if d == 0 and eave:
                                outw = OPP[f]
                                s.soft(x, y - 1, z, st(n(line + '_shingle_stairs'), facing=f, half='top') if (x + z) % 2 == 0 else
                                       st(n(line + '_eave_bracket'), facing=outw))
                        for yy in range(y - p + 1, y):
                            s.put(x, yy, z, sh)
            x1 += 1; z1 += 1; x2 -= 1; z2 -= 1; d += 1
        if top_ring:
            a, b, c, e, y = top_ring
            if a == c and b == e:
                s.put(a, y + 1, b, n(line + '_finial') + '|facing=north')
            elif a == c:       # ridge along z
                for z in range(b, e + 1):
                    k = 'ridge_end' if z in (b, e) else 'ridge_cap'
                    f = 'north' if z == b else 'south' if z == e else 'east'
                    s.put(a, y + 1, z, st(n(line + '_' + k), facing=f))
            else:              # ridge along x
                for x in range(a, c + 1):
                    k = 'ridge_end' if x in (a, c) else 'ridge_cap'
                    f = 'west' if x == a else 'east' if x == c else 'north'
                    s.put(x, y + 1, b, st(n(line + '_' + k), facing=f))
        return y0 + d * p

    def hip(s, x1, z1, x2, z2, y0, mat, core, p=1, oh=1, cap=None, eave=True, line=None):
        """Pyramid/hip roof; ends in a ridge or point. line: build it from the rooftop.py family of a bloodline."""
        if line:
            return s.hip_line(x1, z1, x2, z2, y0, line, p, oh, eave)
        x1 -= oh; z1 -= oh; x2 += oh; z2 += oh
        d = 0
        while x1 <= x2 and z1 <= z2:
            y = y0 + d * p
            for x in range(x1, x2 + 1):
                for z in range(z1, z2 + 1):
                    if x in (x1, x2) or z in (z1, z2):
                        if x1 == x2 or z1 == z2:
                            s.put(x, y, z, core)
                            s.put(x, y + 1, z, cap or slab(mat))
                            continue
                        f = 'south' if z == z1 else 'north' if z == z2 else 'east' if x == x1 else 'west'
                        if (x in (x1, x2)) and (z in (z1, z2)):
                            f = {(x1, z1): 'east', (x2, z1): 'south', (x2, z2): 'west', (x1, z2): 'north'}[(x, z)]
                            s.put(x, y, z, st(mat + '_stairs', facing=f, half='bottom', shape='outer_right'))
                        else:
                            s.put(x, y, z, stairs(mat, f))
                            if d == 0 and eave and (x + z) % 2 == 0:
                                s.soft(x, y - 1, z, stairs(mat, f, 'top'))
                        for yy in range(y - p + 1, y):
                            s.put(x, yy, z, core)
            x1 += 1; z1 += 1; x2 -= 1; z2 -= 1; d += 1
        return y0 + d * p

    def cone(s, cx, y0, cz, r, h, mat, tip='lightning_rod', inner=None):
        """Spire: stairs facing the axis on every ring (full blocks on the diagonals as hip ribs)."""
        sb = stair_base(mat)
        for t in range(h):
            rad = r * (1 - t / h)
            R = int(math.ceil(rad)) + 1
            for x in range(cx - R, cx + R + 1):
                for z in range(cz - R, cz + R + 1):
                    dx, dz = x - cx, z - cz
                    d = math.hypot(dx, dz)
                    if rad - 1.2 < d <= rad + .01:
                        if sb and abs(abs(dx) - abs(dz)) > 0 and d > .5:
                            f = ('west' if dx > 0 else 'east') if abs(dx) > abs(dz) else ('north' if dz > 0 else 'south')
                            s.put(x, y0 + t, z, stairs(sb, f))
                        else:
                            s.put(x, y0 + t, z, mat)
                    elif d <= rad - 1.2 and inner:
                        s.put(x, y0 + t, z, inner)
        s.put(cx, y0 + h, cz, mat)
        if tip:
            for i, k in enumerate(tip if isinstance(tip, (list, tuple)) else [tip]):
                s.put(cx, y0 + h + 1 + i, cz, k)

    def dome(s, cx, y0, cz, r, mat, ry=None, glass=None, inner_air=True, rib=None):
        ry = ry or r
        R = int(r) + 1
        for x in range(cx - R, cx + R + 1):
            for z in range(cz - R, cz + R + 1):
                for y in range(0, int(ry) + 2):
                    d = math.sqrt(((x - cx) / r) ** 2 + ((z - cz) / r) ** 2 + (y / ry) ** 2)
                    if d <= 1.0:
                        th = 1.0 / max(r, 1) * 1.25
                        if d > 1 - th:
                            k = mat
                            if glass and glass(x - cx, y, z - cz):
                                k = glass(x - cx, y, z - cz)
                            if rib and (x == cx or z == cz):
                                k = rib
                            s.put(x, y0 + y, z, k)
                        elif inner_air:
                            s.put(x, y0 + y, z, 'air')

    # walls & openings ------------------------------------------------
    def wp(s, axis, fixed, u, y):
        return (u, y, fixed) if axis == 'x' else (fixed, y, u)

    def lancet(s, axis, fixed, c, y, h, glass, w=1, frame=None, out=0, jamb=None, mull=None):
        """A pointed window in the wall plane. w=1 single, w=3 triple with a pointed head and a mullion.
        frame: keystone (and arch shoulders for w>=3); jamb: reveal blocks beside the glass (default s.jamb);
        out: +-1 puts a sill under and a drip hood over the window on that side."""
        half = w // 2
        jamb = jamb if jamb is not None else s.jamb
        ul, ur = ('west', 'east') if axis == 'x' else ('north', 'south')
        for du in range(-half, half + 1):
            hh = h if du == 0 else h - 1
            for yy in range(y, y + hh):
                k = glass
                if w >= 3 and du == 0 and (mull or s.mull) and yy < y + h - 2:
                    k = mull or s.mull
                s.put(*s.wp(axis, fixed, c + du, yy), k)
        if frame:
            s.put(*s.wp(axis, fixed, c, y + h), frame)
            if w >= 3:
                s.put(*s.wp(axis, fixed, c - half, y + h - 1), stairs(s.trim, ur, 'top'))
                s.put(*s.wp(axis, fixed, c + half, y + h - 1), stairs(s.trim, ul, 'top'))
        if jamb:
            for du in (-half - 1, half + 1):
                for yy in range(y, y + h - (0 if w == 1 else 1)):
                    p = s.wp(axis, fixed, c + du, yy)
                    cur = s.at(*p)
                    if cur and cur != 'air' and 'glass' not in cur and 'pane' not in cur and 'door' not in cur:
                        s.put(*p, jamb)
        if out:
            for du in range(-half, half + 1):
                for yy, kind in ((y - 1, 'sill'), (y + h - (1 if du else 0) + (1 if frame and du == 0 else 0), 'hood')):
                    x, y_, z = s.wp(axis, fixed, c + du, yy)
                    if axis == 'x':
                        z += out
                    else:
                        x += out
                    s.soft(x, y_, z, out_sill(axis, out, s.trim))

    def rose(s, axis, fixed, cu, cy, r, frame, glass, core=None, spokes=8):
        R = int(r) + 1
        for du in range(-R, R + 1):
            for dy in range(-R, R + 1):
                d = math.hypot(du, dy)
                if d > r + .3:
                    continue
                th = math.atan2(dy, du)
                if d > r - .8:
                    k = frame
                elif d < 1.2:
                    k = core or frame
                elif abs(math.sin(spokes / 2 * th)) < .22 and d > 1.5:
                    k = frame
                else:
                    k = glass(d, th) if callable(glass) else glass
                s.put(*s.wp(axis, fixed, cu + du, cy + dy), k)

    def door2(s, x, y, z, mat, facing, hinge='left'):
        s.put(x, y, z, door(mat, facing, 'lower', hinge))
        s.put(x, y + 1, z, door(mat, facing, 'upper', hinge))

    def pillar(s, x, z, y1, y2, mat, base=None, cap=None):
        s.fill(x, y1, z, x, y2, z, mat)
        if base:
            s.put(x, y1, z, base)
        if cap:
            s.put(x, y2, z, cap)

    def stair_run(s, x, y, z, dx, dz, n_, mat, width=1, support=None, down=False):
        """Straight stair: n_ steps starting at (x,y,z) moving (dx,dz) and rising 1 per step (or falling)."""
        face = {(1, 0): 'east', (-1, 0): 'west', (0, 1): 'south', (0, -1): 'north'}[(dx, dz)]
        if down:
            face = OPP[face]
        px, pz = (-dz, dx)
        for i in range(n_):
            yy = y + (-i if down else i)
            for w in range(width):
                X, Z = x + dx * i + px * w, z + dz * i + pz * w
                s.put(X, yy, Z, stairs(mat, face))
                for h in range(1, 4):
                    s.put(X, yy + h, Z, 'air')
                if support:
                    s.put(X, yy - 1, Z, support)

    def spiral(s, cells, y0, y1, mat, support=None, clear=3):
        """Stairs following an ordered loop of cells, rising one per cell."""
        L = len(cells)
        y = y0
        i = 0
        while y <= y1:
            x, z = cells[i % L]
            nx, nz = cells[(i + 1) % L]
            dx, dz = nx - x, nz - z
            f = 'east' if dx > 0 else 'west' if dx < 0 else 'south' if dz > 0 else 'north'
            s.put(x, y, z, stairs(mat, f))
            if support:
                s.put(x, y - 1, z, support)
            for h in range(1, clear + 1):
                if y + h <= y1 + clear:
                    s.put(x, y + h, z, 'air')
            y += 1
            i += 1

    def ring_cells(s, cx, cz, r):
        cells = []
        R = int(r) + 1
        for x in range(cx - R, cx + R + 1):
            for z in range(cz - R, cz + R + 1):
                d = math.hypot(x - cx, z - cz)
                if r - .5 < d <= r + .5:
                    cells.append((math.atan2(z - cz, x - cx), x, z))
        cells.sort()
        out = []
        for _, x, z in cells:
            if out and abs(out[-1][0] - x) + abs(out[-1][1] - z) == 2 and out[-1][0] != x and out[-1][1] != z:
                out.append((x, out[-1][1]))
            out.append((x, z))
        res = []
        for c in out:
            if c not in res:
                res.append(c)
        return res

    def rect_cells(s, x1, z1, x2, z2):
        c = [(x, z1) for x in range(x1, x2)] + [(x2, z) for z in range(z1, z2)] + \
            [(x, z2) for x in range(x2, x1, -1)] + [(x1, z) for z in range(z2, z1, -1)]
        return c

    # set pieces -------------------------------------------------------
    def altar(s, x, y, z, dais, edge, color='', posts=None, rug=None):
        """Pact altar on a 5x5 dais at floor y (altar at y+1), with unlit candles inside the rite radius."""
        s.fill(x - 2, y, z - 2, x + 2, y, z + 2, dais)
        for dx in range(-3, 4):
            for dz in range(-3, 4):
                if max(abs(dx), abs(dz)) == 3:
                    f = 'south' if dz == -3 else 'north' if dz == 3 else 'east' if dx == -3 else 'west'
                    s.put(x + dx, y, z + dz, stairs(edge, OPP[f]) if edge else None)
        s.air(x - 2, y + 1, z - 2, x + 2, y + 3, z + 2)
        s.put(x, y + 1, z, n('pact_altar'))
        for dx, dz in [(-2, -2), (2, -2), (-2, 2), (2, 2), (0, -2), (0, 2), (-2, 0), (2, 0)]:
            s.put(x + dx, y + 1, z + dz, candle(color, 4 if dx and dz else 2))
        if posts:
            for dx, dz in [(-3, -3), (3, -3), (-3, 3), (3, 3)]:
                s.put(x + dx, y + 1, z + dz, posts)
                s.put(x + dx, y + 2, z + dz, candle(color, 3))
        if rug:
            for dx, dz in [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)]:
                s.put(x + dx, y + 1, z + dz, rug)

    def chandelier(s, x, y, z, k, chain=2):
        for i in range(chain):
            s.put(x, y - i, z, 'iron_chain')
        s.put(x, y - chain, z, k)

    def arena(s, x1, z1, x2, z2, y, floor, pillar, ph, accent=None, cover=4, cap=None):
        """Open fighting floor with cover pillars at a ring of positions and a lair-ready centre."""
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                s.put(x, y, z, floor(x, z) if callable(floor) else floor)
        cx, cz = (x1 + x2) // 2, (z1 + z2) // 2
        rx, rz = (x2 - x1) // 2, (z2 - z1) // 2
        pts = []
        for i in range(cover * 2):
            a = math.pi * 2 * i / (cover * 2) + math.pi / (cover * 2)
            pts.append((cx + round(math.cos(a) * rx * .55), cz + round(math.sin(a) * rz * .55)))
        s.last_pillars = pts
        for px, pz in pts:
            for dx in (0, 1):
                for dz in (0, 1):
                    s.fill(px + dx, y + 1, pz + dz, px + dx, y + ph, pz + dz, pillar)
                    if cap:
                        s.put(px + dx, y + ph + 1, pz + dz, cap)
        if accent:
            s.ring(cx, y, cz, min(rx, rz) * .35, accent, 1)
        return cx, cz

    def connect(s):
        """Resolve pane, bar, fence and wall connections (jigsaw pieces place with known shapes)."""
        def kind(k):
            if k is None:
                return None
            name = k.split('|')[0]
            if name.endswith('_pane') or name in ('iron_bars', 'copper_bars') or name.endswith('copper_bars') \
                    or name.split(':')[-1] in ('vesper_chalice', 'vesper_moon', 'frost_moon', 'dawn_sun'):   # Lancet tracery windows
                return 'pane'
            if name.endswith('_fence') and 'gate' not in name:
                return 'fence'
            if name.endswith('_wall') and 'crucifix' not in name and 'torch' not in name and 'sign' not in name and 'banner' not in name:
                return 'wall'
            return None

        def solid(k):
            if k is None or k == 'air':
                return False
            name = k.split('|')[0]
            if name.startswith('noctis:') and not name.endswith(('_stairs', '_slab', '_wall', '_fence', '_door', '_trapdoor', '_button', '_plate')):
                # Any full opaque Noctis cube closes a pane (stone families, planks, ...); glass blocks too, as in vanilla.
                return name.endswith('glass') or bool(full_cube(k))
            bad = ('_stairs', '_slab', 'lantern', 'candle', 'chain', 'carpet', 'torch', 'door', 'trapdoor', 'leaves', 'glass', 'rod',
                   'chest', 'barrel', 'campfire', 'fire', 'water', 'lava', 'cobweb', 'sign', 'banner', 'button', 'skull', 'head', 'pot',
                   'noctis:', 'bush', 'grass', 'fern', 'flower', 'rose', 'vine', 'roots', 'sapling', 'snow', 'rail', 'bell', 'anvil',
                   'lectern', 'bed', 'spawner', 'scaffold', 'dripstone', 'amethyst_cluster', 'bud', 'ladder', 'hay', 'web', 'tulip', 'poppy',
                   'dandelion', 'lily', 'kelp', 'sea', 'coral', 'mushroom', 'end_rod', 'pickle', 'grindstone', 'cauldron', 'brewing', 'enchanting')
            if any(b in name for b in bad):
                n_ = name
                if n_.startswith('noctis:') and any(c in n_ for c in ('bricks', 'tiles', 'masonry', 'planks', 'log', 'velvet', 'tracery', 'fur_block', 'trim', 'altar', 'sod', 'road', 'press', 'runeforge')) and not any(c in n_ for c in ('_stairs', '_slab', '_wall', 'glass')):
                    return True
                if name in ('minecraft:glass',) or name.endswith('stained_glass') or name == 'glass' or name == 'tinted_glass':
                    return True
                if name in ('hay_block', 'snow_block', 'sea_lantern', 'mushroom_stem', 'red_mushroom_block', 'brown_mushroom_block'):
                    return True
                return False
            return True

        # Beds: the head lies one block along `facing` from the foot (BedBlock). Generators wrote it both ways round, which draws the
        # pillow at the wrong end and makes the bed pop off the first time a neighbour updates. Turn the pair to match the blocks.
        flip = {'north': 'south', 'south': 'north', 'west': 'east', 'east': 'west'}
        vec = {'north': (0, -1), 'south': (0, 1), 'west': (-1, 0), 'east': (1, 0)}
        for (x, y, z), k in list(s.b.items()):
            if not k or '_bed|' not in k or 'part=foot' not in k:
                continue
            name, _, pr = k.partition('|')
            props = dict(kv.split('=', 1) for kv in pr.split(','))
            if props.get('facing') not in vec:
                continue
            dx, dz = vec[props['facing']]
            hk = s.b.get((x + dx, y, z + dz))
            if hk and hk.startswith(name + '|') and 'part=head' in hk:
                continue
            rev = (x - dx, y, z - dz)
            hk = s.b.get(rev)
            if hk and hk.startswith(name + '|') and 'part=head' in hk:
                for q, kk in ((rev, hk), ((x, y, z), k)):
                    n2, _, p2 = kk.partition('|')
                    d2 = dict(kv.split('=', 1) for kv in p2.split(','))
                    d2['facing'] = flip[props['facing']]
                    s.b[q] = n2 + '|' + ','.join(f'{a_}={b_}' for a_, b_ in d2.items())
        # Minecraft rules a template must respect (tools/support_lint.py checks them): a falling block over air falls the moment the piece loads,
        # and a prop in the cell above a bottom slab hangs half a block above it (a torch, lantern or candle also cannot stand there).
        steady = {'sand': 'smooth_sandstone', 'red_sand': 'smooth_red_sandstone', 'gravel': 'tuff', 'suspicious_sand': 'smooth_sandstone', 'suspicious_gravel': 'tuff'}
        for (x, y, z), k in list(s.b.items()):
            if not k or y <= 0:
                continue
            bare = k.split('|')[0].split(':')[-1]
            if bare in steady and s.b.get((x, y - 1, z)) in (None, 'air', 'minecraft:air', 'cave_air'):
                s.b[(x, y, z)] = 'minecraft:' + steady[bare]
            below = s.b.get((x, y - 1, z))
            if below and bare.endswith(('lantern', 'candle', 'torch', 'brazier', 'candelabra', 'candlestick', 'street_lamp')) and 'wall' not in bare \
                    and below.split('|')[0].endswith('_slab') and 'type=bottom' in below:
                s.b[(x, y - 1, z)] = below.replace('type=bottom', 'type=double')
        for (x, y, z), k in list(s.b.items()):
            kd = kind(k)
            if not kd:
                continue
            name = k.split('|')[0]
            props = {}
            if '|' in k:
                for kv in k.split('|')[1].split(','):
                    a, b = kv.split('=')
                    props[a] = b
            con = {}
            for d, (dx, dz) in DIRS.items():
                nb = s.b.get((x + dx, y, z + dz))
                nk = kind(nb)
                c = solid(nb) or (nk is not None and (nk == kd or kd == 'wall' and nk in ('pane', 'wall') or kd == 'pane' and nk in ('pane', 'wall')))
                if kd == 'fence' and nb and 'fence_gate' in nb:
                    c = True
                con[d] = c
            if kd == 'wall':
                above = s.b.get((x, y + 1, z))
                tall = above is not None and solid(above)
                for d in DIRS:
                    props[d] = ('tall' if tall else 'low') if con[d] else 'none'
                straight = (con['north'] and con['south'] and not con['east'] and not con['west']) or \
                           (con['east'] and con['west'] and not con['north'] and not con['south'])
                props['up'] = 'false' if straight and not (above and kind(above) == 'wall') and not (above and 'candle' in above or above and 'lantern' in above) else 'true'
            else:
                for d in DIRS:
                    props[d] = 'true' if con[d] else 'false'
            s.b[(x, y, z)] = name + '|' + ','.join(f'{a}={b}' for a, b in props.items())

    # output -----------------------------------------------------------
    def save(s):
        s.connect()
        palette = []
        index = {}
        entries = []
        for pos in sorted(s.b, key=lambda p: (p[1], p[0], p[2])):
            k = s.b[pos]
            name, _, props = k.partition('|')
            if ':' not in name:
                name = 'minecraft:' + name
            key = name + ('|' + props if props else '')
            if key not in index:
                index[key] = len(palette)
                c = Compound(Name=String(name))
                if props:
                    c['Properties'] = Compound({kv.split('=')[0]: String(kv.split('=')[1]) for kv in props.split(',')})
                palette.append(c)
            e = Compound(pos=List[Int](list(pos)), state=Int(index[key]))
            if pos in s.tiles:
                e['nbt'] = s.tiles[pos]
            entries.append(e)
        ymax = max(p[1] for p in s.b) + 1
        size = [s.sx, ymax, s.sz]
        p = D / 'structure' / (s.id + '.nbt')
        p.parent.mkdir(parents=True, exist_ok=True)
        File(dict(DataVersion=Int(4786), size=List[Int](size), blocks=List[Compound](entries), palette=List[Compound](palette),
                  entities=List[Compound](s.ent))).save(p, gzipped=True)
        return size, len(entries)


def out_sill(axis, out, trim='polished_blackstone_brick'):
    if axis == 'x':
        return stairs(trim, 'north' if out > 0 else 'south', 'top')
    return stairs(trim, 'west' if out > 0 else 'east', 'top')


_stair_cache = {}


def stair_base(block):
    """Base name b such that b + '_stairs' exists (bricks -> brick, planks -> wood, block -> ''), or None."""
    if block in _stair_cache:
        return _stair_cache[block]
    name = block.split('|')[0]
    ns = ''
    if ':' in name:
        ns, name = name.split(':')
        ns += ':'
    cands = [name]
    for suf, rep in (('_bricks', '_brick'), ('_tiles', '_tile'), ('_planks', ''), ('_block', ''), ('s', '')):
        if name.endswith(suf):
            cands.append(name[: -len(suf)] + rep)
    out = None
    for c in cands:
        if A.blockstate(('minecraft:' if not ns else ns) + c + '_stairs'):
            out = ns + c
            break
    _stair_cache[block] = out
    return out


# ---------------------------------------------------------------- renderer
COL = [
    ('pale_oak_leaves', (205, 210, 200)), ('cherry_leaves', (230, 160, 190)), ('azalea_leaves', (95, 122, 55)), ('spruce_leaves', (50, 85, 55)),
    ('_leaves', (58, 100, 44)),
    ('vesper_stained_glass', (150, 25, 55)), ('frost_stained_glass', (150, 205, 235)), ('dawn_stained_glass', (250, 205, 95)),
    ('gloom_brick', (58, 44, 66)), ('vesper_tracery', (105, 30, 55)), ('oxblood_velvet', (115, 18, 34)), ('rimewood_log', (120, 130, 140)),
    ('rimewood', (165, 175, 182)), ('fur_', (135, 112, 88)), ('sun_tile', (232, 190, 95)), ('gilded_trim', (222, 178, 62)),
    ('frost_tile', (172, 205, 225)), ('amber_masonry', (205, 150, 80)), ('pact_altar', (160, 25, 70)), ('blood_basin', (120, 25, 30)),
    ('blood_press', (100, 40, 40)), ('runeforge', (80, 60, 90)), ('coffin', (72, 40, 30)), ('bloodrose', (190, 20, 45)),
    ('warding_lantern', (250, 220, 140)), ('howl_stone', (150, 160, 190)), ('bounty_board', (140, 100, 60)), ('night_road', (50, 45, 55)),
    ('dusk_sod', (70, 60, 80)), ('sable_log', (45, 35, 45)), ('garnet_leaves', (130, 30, 50)), ('wine_leaves', (95, 25, 60)),
    ('pale_leaves', (200, 205, 215)), ('vesper_lamp', (240, 90, 120)), ('heart_bloom', (210, 40, 80)), ('ghost_bloom', (200, 220, 240)),
    ('mourning_grass', (80, 70, 90)), ('velvet', (130, 20, 40)), ('candelabra', (230, 190, 90)), ('chandelier', (240, 180, 90)),
    ('wine_rack', (90, 50, 40)), ('gargoyle', (70, 70, 80)), ('mirror', (180, 200, 210)), ('dining_table', (80, 45, 30)),
    ('fur_rug', (140, 115, 90)), ('log_bench', (110, 80, 55)), ('bone_totem', (225, 215, 190)), ('skull_trophy', (220, 210, 190)),
    ('hide_drum', (160, 120, 80)), ('hunting_spoils', (130, 90, 60)), ('crucifix', (90, 90, 100)), ('pew', (110, 75, 45)),
    ('font', (150, 190, 220)), ('candlestick', (220, 180, 80)), ('weapon_rack', (110, 90, 70)), ('sun_lectern', (225, 185, 90)),
    ('reliquary', (230, 200, 120)),
    ('crying_obsidian', (70, 25, 110)), ('obsidian', (28, 20, 42)), ('purpur', (170, 122, 170)), ('end_stone', (222, 222, 165)),
    ('end_rod', (245, 240, 235)), ('amethyst', (150, 100, 205)), ('chorus', (130, 90, 130)),
    ('deepslate_tile', (52, 52, 58)), ('deepslate_brick', (70, 70, 76)), ('polished_deepslate', (74, 74, 78)), ('chiseled_deepslate', (60, 60, 66)),
    ('deepslate', (82, 82, 88)), ('gilded_blackstone', (70, 50, 30)), ('blackstone', (42, 36, 44)), ('basalt', (78, 78, 84)),
    ('mossy', (96, 118, 86)), ('cracked_stone', (112, 112, 112)), ('stone_brick', (122, 122, 122)), ('cobble', (116, 116, 116)),
    ('smooth_stone', (160, 160, 160)), ('andesite', (136, 136, 137)), ('diorite', (192, 192, 192)), ('granite', (152, 106, 90)),
    ('calcite', (226, 226, 222)), ('quartz', (236, 230, 224)), ('tuff', (106, 108, 98)), ('mud_brick', (140, 108, 82)),
    ('packed_mud', (140, 105, 75)), ('red_nether', (95, 15, 18)), ('nether_brick', (58, 28, 34)), ('netherrack', (110, 50, 50)),
    ('resin', (210, 100, 30)), ('bricks', (150, 82, 66)), ('brick', (150, 82, 66)), ('crimson_nylium', (130, 30, 30)),
    ('crimson_roots', (150, 20, 30)), ('crimson_fungus', (150, 40, 40)), ('weeping', (140, 20, 20)), ('crimson', (110, 42, 62)),
    ('warped_wart', (20, 120, 120)), ('warped', (42, 112, 110)), ('nether_wart', (120, 10, 10)), ('shroomlight', (245, 155, 70)),
    ('soul_sand', (80, 60, 50)), ('soul_soil', (75, 57, 45)), ('soul', (90, 200, 215)), ('magma', (180, 75, 30)), ('lava', (235, 115, 20)),
    ('water', (45, 80, 200)), ('blue_ice', (110, 155, 235)), ('packed_ice', (145, 175, 232)), ('ice', (160, 190, 245)),
    ('snow', (240, 245, 252)), ('powder_snow', (235, 240, 250)),
    ('pale_oak', (222, 214, 210)), ('dark_oak', (66, 44, 24)), ('spruce', (104, 78, 48)), ('birch', (200, 186, 130)),
    ('jungle', (160, 115, 80)), ('mangrove', (118, 52, 46)), ('cherry', (226, 172, 166)), ('acacia', (170, 96, 54)),
    ('bamboo', (192, 172, 82)), ('oak', (160, 128, 80)),
    ('tinted_glass', (50, 40, 55)), ('glass', (185, 215, 225)), ('copper_bulb', (230, 150, 80)), ('oxidized', (82, 162, 132)),
    ('weathered', (108, 152, 112)), ('exposed', (160, 128, 100)), ('copper', (192, 108, 78)), ('lightning_rod', (200, 120, 90)),
    ('iron_chain', (55, 55, 65)), ('iron_bars', (95, 95, 105)), ('iron_block', (215, 215, 218)), ('iron', (180, 180, 185)),
    ('gold', (242, 202, 62)), ('diamond', (100, 230, 225)), ('emerald', (60, 200, 100)), ('lapis', (40, 70, 170)), ('redstone_block', (180, 20, 10)),
    ('sea_lantern', (200, 232, 228)), ('prismarine', (90, 160, 150)), ('dark_prismarine', (50, 95, 80)),
    ('soul_lantern', (90, 200, 215)), ('lantern', (245, 195, 95)), ('froglight', (240, 222, 150)), ('glowstone', (242, 212, 130)),
    ('campfire', (240, 140, 40)), ('fire', (245, 120, 30)), ('torch', (245, 200, 90)), ('candle', (232, 220, 190)),
    ('bone_block', (226, 220, 200)), ('skull', (205, 205, 195)), ('skeleton', (205, 205, 195)), ('wither', (40, 40, 40)),
    ('hay', (202, 172, 52)), ('bookshelf', (122, 82, 52)), ('barrel', (132, 96, 60)), ('chest', (152, 112, 52)), ('coal_block', (26, 26, 28)),
    ('cobweb', (232, 232, 236)), ('spawner', (40, 50, 70)), ('target', (220, 200, 190)), ('anvil', (70, 70, 72)), ('bell', (240, 200, 60)),
    ('lectern', (160, 120, 70)), ('cauldron', (60, 60, 64)), ('furnace', (110, 110, 110)), ('smoker', (100, 90, 80)),
    ('blast_furnace', (90, 90, 95)), ('grindstone', (140, 140, 140)), ('crafting', (140, 100, 60)), ('cartography', (120, 100, 80)),
    ('fletching', (180, 170, 120)), ('loom', (150, 120, 100)), ('stonecutter', (120, 120, 120)), ('smithing', (60, 50, 60)),
    ('enchanting', (90, 30, 40)), ('brewing', (200, 180, 120)), ('jukebox', (110, 70, 50)), ('scaffold', (190, 160, 100)),
    ('ladder', (150, 115, 70)), ('flower_pot', (130, 70, 50)), ('dripstone', (130, 100, 80)), ('pointed', (130, 100, 80)),
    ('grass_block', (92, 140, 62)), ('moss', (90, 120, 50)), ('dirt_path', (150, 125, 75)), ('coarse_dirt', (112, 82, 56)),
    ('rooted_dirt', (120, 88, 60)), ('podzol', (100, 70, 40)), ('mycelium', (115, 95, 110)), ('dirt', (125, 90, 62)),
    ('mud', (62, 56, 60)), ('red_sandstone', (186, 102, 40)), ('sandstone', (216, 202, 150)), ('red_sand', (190, 102, 50)),
    ('sand', (220, 210, 160)), ('gravel', (130, 125, 122)), ('clay', (160, 165, 178)), ('terracotta', (152, 95, 68)),
    ('stone', (126, 126, 126)), ('azalea', (95, 122, 55)), ('leaves', (58, 108, 48)), ('vine', (60, 110, 40)), ('lichen', (120, 140, 120)),
    ('roots', (110, 90, 60)), ('short_grass', (100, 150, 70)), ('tall_grass', (100, 150, 70)), ('fern', (80, 130, 60)),
    ('bush', (70, 120, 55)), ('sapling', (80, 140, 60)), ('lily', (60, 130, 60)), ('kelp', (60, 120, 40)), ('seagrass', (60, 120, 40)),
    ('poppy', (200, 30, 30)), ('tulip', (220, 80, 80)), ('rose_bush', (180, 30, 40)), ('allium', (180, 110, 200)),
    ('cornflower', (80, 110, 220)), ('dandelion', (240, 220, 40)), ('lilac', (200, 150, 200)), ('peony', (230, 170, 200)),
    ('wither_rose', (30, 30, 30)), ('lily_of', (240, 240, 240)), ('azure', (220, 230, 240)), ('oxeye', (240, 240, 230)),
    ('sweet_berry', (80, 100, 50)), ('mushroom', (180, 60, 50)), ('pumpkin', (220, 130, 30)), ('melon', (120, 160, 40)),
    ('sculk', (20, 40, 50)), ('slime', (120, 200, 100)), ('honey', (230, 170, 40)), ('beehive', (200, 160, 90)),
    ('target', (220, 200, 190)), ('tnt', (200, 50, 40)), ('crafter', (100, 90, 90)),
]
DYE = {'white': (235, 235, 235), 'light_gray': (160, 160, 155), 'gray': (72, 76, 80), 'black': (25, 25, 30), 'red': (160, 38, 36),
       'orange': (236, 120, 20), 'yellow': (245, 200, 50), 'lime': (110, 185, 30), 'green': (85, 110, 30), 'cyan': (22, 140, 145),
       'light_blue': (60, 175, 220), 'blue': (55, 60, 160), 'purple': (120, 45, 170), 'magenta': (180, 65, 170), 'pink': (235, 140, 170),
       'brown': (115, 75, 45)}
def _hex(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def _mix(a, b, f):
    return tuple(int(a[i] * (1 - f) + b[i] * f) for i in range(3))


for _ln, _c in palette.LINES.items():
    _d, _s, _l = _hex(_c['dominant']), _hex(_c['second']), _hex(_c['light'])
    COL[:0] = [(_ln + '_stained_glass', _d), (_ln + '_brick', _mix(_mix(_s, _d, .35), (128, 128, 128), .15)),
               (_ln + '_lantern', _l), (_ln + '_banner', _d)]
_cache = {}
_unknown = set()


def colour(k):
    if k in _cache:
        return _cache[k]
    name = k.split('|')[0].split(':')[-1]
    c = None
    for dname in sorted(DYE, key=len, reverse=True):
        if name.startswith(dname + '_') and any(t in name for t in ('wool', 'carpet', 'concrete', 'terracotta', 'glass', 'candle', 'banner', 'bed', 'shulker')):
            c = DYE[dname]
            if 'terracotta' in name:
                c = tuple(int(v * .7 + 40) for v in c)
            break
    if c is None:
        for key, v in COL:
            if key in name:
                c = v
                break
    if c is None:
        _unknown.add(name)
        h = hash(name)
        c = (100 + h % 100, 100 + (h >> 8) % 100, 100 + (h >> 16) % 100)
    _cache[k] = c
    return c


THIN = ('_pane', 'iron_bars', 'chain', 'fence', '_wall', 'lantern', 'candle', 'rod', 'torch', 'carpet', 'noctis:', 'leaves', 'glass')


def shape_of(k):
    name = k.split('|')[0]
    if name.endswith('_slab'):
        return 'slab'
    if any(t in name for t in ('carpet', 'rug', 'snow|')) or name in ('snow',):
        return 'flat'
    if name in ('grass_block', 'dusk_sod', 'noctis:dusk_sod'):
        return 'cube'
    if any(t in name for t in ('_pane', 'iron_bars', 'chain', 'fence', 'rod', 'torch', 'candle', 'lantern', 'short_grass', 'tall_grass', 'fern', 'mourning_grass',
                               'flower', 'poppy', 'tulip', 'roots', 'vine', 'cobweb', 'sapling', 'lily', 'bush', 'dandelion',
                               'cornflower', 'allium', 'bloom', 'bloodrose', 'kelp', 'seagrass', 'candelabra', 'candlestick', 'dripstone')):
        return 'thin'
    if name.endswith('_wall') and 'crucifix' not in name:
        return 'post'
    return 'cube'


def is_opaque(k):
    if k is None or k == 'air':
        return False
    name = k.split('|')[0]
    return shape_of(k) == 'cube' and not any(t in name for t in ('glass', 'leaves', 'water', 'lava', 'ice', 'noctis:velvet', 'noctis:gothic',
                                                                    'noctis:crimson_ch', 'noctis:bat', 'noctis:dining', 'noctis:chapel',
                                                                    'stairs', 'door', 'lantern', 'chest', 'bed', 'spawner'))


# ---------------------------------------------------------------- model-based renderer
# Reads the real block models and textures (vanilla from the local 26.1 client jar, Noctis from
# src/main/resources) and draws every block state as an isometric sprite built from its model
# elements, so stairs, slabs, walls, panes, props and plants show their true shapes. Without the
# jar it falls back to flat colours from COL.
MCJAR = Path(os.environ.get('NOCTIS_MC_JAR', str(Path.home() / 'AppData/Roaming/PrismLauncher/libraries/com/mojang/minecraft/26.1/minecraft-26.1-client.jar')))


def parse_state(k):
    name, _, pr = k.partition('|')
    if ':' not in name:
        name = 'minecraft:' + name
    props = dict(kv.split('=', 1) for kv in pr.split(',')) if pr else {}
    return name, props


class Assets:
    def __init__(s):
        s.jar = zipfile.ZipFile(MCJAR) if MCJAR.is_file() else None
        s.jc, s.tc, s.mc = {}, {}, {}

    @staticmethod
    def split(ref, default='minecraft'):
        return tuple(ref.split(':', 1)) if ':' in ref else (default, ref)

    def raw(s, ns, path):
        if ns == 'minecraft':
            if s.jar is None:
                return None
            try:
                return s.jar.read('assets/minecraft/' + path)
            except KeyError:
                return None
        p = RES / 'assets' / ns / path
        return p.read_bytes() if p.is_file() else None

    def json(s, ns, path):
        k = (ns, path)
        if k not in s.jc:
            b = s.raw(ns, path)
            s.jc[k] = json.loads(b) if b else None
        return s.jc[k]

    def blockstate(s, name):
        ns, p = s.split(name)
        return s.json(ns, f'blockstates/{p}.json')

    def model(s, ref):
        if ref in s.mc:
            return s.mc[ref]
        textures, elements, cur, depth = {}, None, s.split(ref), 0
        while cur and depth < 12:
            m = s.json(cur[0], f'models/{cur[1]}.json')
            if m is None:
                break
            for a, b in m.get('textures', {}).items():
                textures.setdefault(a, b)
            if elements is None and 'elements' in m:
                elements = m['elements']
            par = m.get('parent')
            cur = s.split(par) if par else None
            depth += 1

        def res(v):
            for _ in range(10):
                if isinstance(v, dict):
                    v = v.get('sprite')
                if isinstance(v, str) and v.startswith('#'):
                    v = textures.get(v[1:])
            return v
        out = ({a: res(b) for a, b in textures.items()}, elements or [])
        s.mc[ref] = out
        return out

    def texture(s, ref):
        if ref in s.tc:
            return s.tc[ref]
        img = None
        if isinstance(ref, str):
            ns, p = s.split(ref)
            b = s.raw(ns, f'textures/{p}.png')
            if b:
                img = Image.open(io.BytesIO(b)).convert('RGBA')
                if img.height > img.width:
                    img = img.crop((0, 0, img.width, img.width))
        s.tc[ref] = img
        return img


A = Assets()
STATE_DEFAULTS = {'shape': 'straight', 'type': 'bottom', 'axis': 'y', 'half': 'bottom', 'attachment': 'floor', 'face': 'floor',
                  'hanging': 'false', 'lit': 'false', 'candles': '1', 'facing': 'north', 'part': 'foot', 'open': 'false', 'powered': 'false',
                  'waterlogged': 'false', 'up': 'true', 'north': 'false', 'south': 'false', 'east': 'false', 'west': 'false', 'age': '0',
                  'blood': '0', 'layers': '1', 'pickles': '1', 'berries': 'false', 'hinge': 'left', 'thickness': 'tip', 'vertical_direction': 'up'}


def _when(w, props):
    if 'OR' in w:
        return any(_when(x, props) for x in w['OR'])
    if 'AND' in w:
        return all(_when(x, props) for x in w['AND'])
    for k, v in w.items():
        val = props.get(k, STATE_DEFAULTS.get(k))
        if val is None or str(val) not in str(v).split('|'):
            return False
    return True


def state_models(k):
    """[(model ref, x, y, uvlock)] that the game would draw for this state."""
    name, props = parse_state(k)
    bs = A.blockstate(name)
    if not bs:
        return []
    out = []
    if 'variants' in bs:
        best, score = None, -1e9
        for key, v in bs['variants'].items():
            sc = 0
            for cond in (key.split(',') if key else []):
                a, b = cond.split('=')
                if a in props:
                    if props[a] != b:
                        sc = -1e9
                        break
                    sc += 1
                elif STATE_DEFAULTS.get(a) == b:
                    sc += .5
            if sc > score:
                best, score = v, sc
        if best is not None:
            v = best[0] if isinstance(best, list) else best
            out.append((v['model'], v.get('x', 0), v.get('y', 0), v.get('uvlock', False)))
    else:
        for part in bs.get('multipart', []):
            if 'when' not in part or _when(part['when'], props):
                v = part['apply'][0] if isinstance(part['apply'], list) else part['apply']
                out.append((v['model'], v.get('x', 0), v.get('y', 0), v.get('uvlock', False)))
    return out


def state_keys(name):
    """Property name -> allowed values, read from the blockstate file."""
    bs = A.blockstate(name)
    keys = {}
    if not bs:
        return None
    if 'variants' in bs:
        for key in bs['variants']:
            for cond in (key.split(',') if key else []):
                a, b = cond.split('=')
                keys.setdefault(a, set()).add(b)
    for part in bs.get('multipart', []):
        def walk(w):
            if 'OR' in w or 'AND' in w:
                for x in w.get('OR', []) + w.get('AND', []):
                    walk(x)
                return
            for a, b in w.items():
                keys.setdefault(a, set()).update(str(b).split('|'))
        if 'when' in part:
            walk(part['when'])
    if 'multipart' in bs:
        for a, v in keys.items():
            if 'true' in v:
                v.add('false')
            if 'low' in v or 'tall' in v:
                v.add('none')
    return keys


EXTRA_PROPS = {'waterlogged': None, 'persistent': ('leaves',), 'distance': ('leaves',), 'type': ('chest',), 'facing': ('chest', 'bed', 'wall_skull', 'wall_head', 'banner', 'shulker', 'decorated_pot', 'wall_sign'), 'cracked': ('decorated_pot',),
               'part': ('bed',), 'occupied': ('bed',), 'rotation': ('skull', 'head', 'banner', 'sign'), 'powered': ('skull', 'head'),
               'power': ('sculk', 'daylight'), 'age': ('kelp', 'cave_vines', 'weeping_vines', 'twisting_vines', 'bamboo'), 'inverted': ('daylight',), 'signal_fire': ('campfire',), 'snowy': ('grass_block', 'podzol', 'mycelium')}
_valid_cache = {}


def validate(t):
    """Unknown blocks and property names/values the game would reject (returns messages)."""
    if A.jar is None:
        return []
    errs = []
    for k in sorted(set(t.b.values())):
        if k in _valid_cache:
            if _valid_cache[k]:
                errs.append(_valid_cache[k])
            continue
        name, props = parse_state(k)
        keys = state_keys(name)
        msg = None
        if keys is None:
            msg = 'unknown block ' + name
        else:
            for p, v in props.items():
                if p in keys:
                    if v not in keys[p]:
                        msg = f'{k}: {p}={v} not in {sorted(keys[p])}'
                elif p in EXTRA_PROPS and (EXTRA_PROPS[p] is None or any(c in name for c in EXTRA_PROPS[p])):
                    pass
                else:
                    msg = f'{k}: unknown property {p}'
        _valid_cache[k] = msg
        if msg:
            errs.append(msg)
    return errs


# ---- geometry
DIRV = {'up': (0, 1, 0), 'down': (0, -1, 0), 'north': (0, 0, -1), 'south': (0, 0, 1), 'west': (-1, 0, 0), 'east': (1, 0, 0)}
VDIR = {v: k for k, v in DIRV.items()}
UAX = {'up': ((1, 0, 0), (0, 0, 1)), 'down': ((1, 0, 0), (0, 0, -1)), 'north': ((-1, 0, 0), (0, -1, 0)), 'south': ((1, 0, 0), (0, -1, 0)),
       'west': ((0, 0, 1), (0, -1, 0)), 'east': ((0, 0, -1), (0, -1, 0))}
SHADE = {'up': 1.0, 'south': .80, 'east': .63}


def _rot(v, rx, ry):
    x, y, z = v
    for _ in range((rx // 90) % 4):
        y, z = z, -y
    for _ in range((ry // 90) % 4):
        x, z = -z, x
    return (x, y, z)


def _default_uv(face, f, t_):
    fx, fy, fz = f
    tx, ty, tz = t_
    return {'up': [fx, fz, tx, tz], 'down': [fx, 16 - tz, tx, 16 - fz], 'north': [16 - tx, 16 - ty, 16 - fx, 16 - fy],
            'south': [fx, 16 - ty, tx, 16 - fy], 'west': [fz, 16 - ty, tz, 16 - fy], 'east': [16 - tz, 16 - ty, 16 - fz, 16 - fy]}[face]


TINT_GRASS, TINT_FOLIAGE = (112, 168, 72), (82, 150, 50)
TINTS = {'water': (63, 118, 228), 'birch_leaves': (128, 167, 85), 'spruce_leaves': (97, 153, 97), 'lily_pad': (32, 128, 48),
         'redstone_wire': (200, 20, 10)}


def _tint(name):
    if name.startswith('noctis:'):
        return (255, 255, 255)
    n_ = name.split(':')[-1]
    if n_ in TINTS:
        return TINTS[n_]
    if 'leaves' in n_ or n_ in ('vine',):
        return TINT_FOLIAGE
    return TINT_GRASS


FALLBACK_BOX = [('chest', (1, 0, 1, 15, 14, 15)), ('_bed', (0, 0, 0, 16, 9, 16)), ('skull', (4, 0, 4, 12, 8, 12)), ('head', (4, 0, 4, 12, 8, 12)),
                ('water', (0, 0, 0, 16, 14, 16)), ('lava', (0, 0, 0, 16, 14, 16)), ('decorated_pot', (1, 0, 1, 15, 16, 15)),
                ('banner', (2, 0, 7, 14, 16, 9)), ('sign', (1, 4, 7, 15, 12, 9))]


def state_elements(k):
    """World-space boxes: [(from, to, {visible face: (texture image, uv, u_dir, v_dir, corner, shade, tint)})]."""
    name, props = parse_state(k)
    boxes = []
    for ref, rx, ry, lock in state_models(k):
        tex, els = A.model(ref)
        if not els:
            continue
        for e in els:
            f, t_ = e['from'], e['to']
            cs = [_rot((x - 8, y - 8, z - 8), rx, ry) for x in (f[0], t_[0]) for y in (f[1], t_[1]) for z in (f[2], t_[2])]
            wf = tuple(min(c[i] for c in cs) + 8 for i in range(3))
            wt = tuple(max(c[i] for c in cs) + 8 for i in range(3))
            faces = {}
            for fname, fd in e.get('faces', {}).items():
                wdir = VDIR.get(_rot(DIRV[fname], rx, ry))
                if wdir not in SHADE:
                    continue
                img = A.texture(tex.get(fd.get('texture', '')[1:], fd.get('texture')))
                if img is None:
                    continue
                if lock:
                    uv = _default_uv(wdir, wf, wt)
                    ud, vd = UAX[wdir]
                    sf, st_ = wf, wt
                else:
                    uv = fd.get('uv') or _default_uv(fname, f, t_)
                    ud, vd = (_rot(a, rx, ry) for a in UAX[fname])
                    sf, st_ = wf, wt
                faces[wdir] = (img, uv, ud, vd, fd.get('tintindex') is not None)
            boxes.append((wf, wt, faces))
    if not boxes:
        tex_, _ = A.model(state_models(k)[0][0]) if state_models(k) else ({}, [])
        part = tex_.get('particle')
        short = name.split(':')[-1]
        if short.endswith('_bed'):
            part = 'minecraft:block/' + short[:-4] + '_wool'
        if short == 'water':
            part = 'minecraft:block/water_still'
        if short == 'lava':
            part = 'minecraft:block/lava_still'
        img = A.texture(part)
        if img is None:
            return None
        box = next((b for key, b in FALLBACK_BOX if key in short), (2, 0, 2, 14, 14, 14))
        f, t_ = box[:3], box[3:]
        faces = {d: (img, _default_uv(d, f, t_), *UAX[d], short == 'water') for d in SHADE}
        boxes.append((tuple(f), tuple(t_), faces))
    return boxes


def _P(x, y, z, s):
    return ((x - z) * s, (x + z) * s / 2 - y * s)


_sprites = {}
_avg = {}


def sprite(k, s):
    """RGBA sprite (2s x 3s) for one block state; anchor = projection of the block's (0,0,0) corner at (s, 2s).
    The extra s on top keeps models that rise above their block (pikes, pyres, braziers) whole."""
    key = (k, s)
    if key in _sprites:
        return _sprites[key]
    boxes = state_elements(k) if A.jar is not None else None
    img = Image.new('RGBA', (2 * s, 3 * s), (0, 0, 0, 0))
    if not boxes:
        c = colour(k)
        d = ImageDraw.Draw(img)
        _flat_box(d, (0, 0, 0), (16, 16, 16), c, s)
        _sprites[key] = img
        return img
    name = parse_state(k)[0]
    tint = _tint(name)
    order = sorted(boxes, key=lambda b: (b[0][0] + b[1][0]) + (b[0][2] + b[1][2]) + (b[0][1] + b[1][1]))
    sc = s / 16
    for f, t_, faces in order:
        for d in ('east', 'south', 'up'):
            if d not in faces:
                continue
            tex, uv, ud, vd, tinted = faces[d]
            # face rectangle in block units (/16)
            if d == 'up':
                quad = [(f[0], t_[1], f[2]), (t_[0], t_[1], f[2]), (t_[0], t_[1], t_[2]), (f[0], t_[1], t_[2])]
            elif d == 'south':
                quad = [(f[0], f[1], t_[2]), (t_[0], f[1], t_[2]), (t_[0], t_[1], t_[2]), (f[0], t_[1], t_[2])]
            else:
                quad = [(t_[0], f[1], f[2]), (t_[0], f[1], t_[2]), (t_[0], t_[1], t_[2]), (t_[0], t_[1], f[2])]
            pts = [_P(x * sc, y * sc, z * sc, 1) for x, y, z in quad]
            pts = [(p[0] + s, p[1] + 2 * s) for p in pts]
            if abs((pts[1][0] - pts[0][0]) * (pts[3][1] - pts[0][1]) - (pts[1][1] - pts[0][1]) * (pts[3][0] - pts[0][0])) < 1e-6:
                # degenerate (zero-thickness plane seen edge-on)
                continue
            # texture corner: minimal along u and v directions
            lo = tuple(f[i] if (ud[i] or vd[i]) > 0 else t_[i] for i in range(3))
            Lu = sum(abs(ud[i]) * (t_[i] - f[i]) for i in range(3))
            Lv = sum(abs(vd[i]) * (t_[i] - f[i]) for i in range(3))
            u0, v0, u1, v1 = uv
            if u1 == u0 or v1 == v0 or Lu == 0 or Lv == 0:
                continue
            O = _P(lo[0] * sc, lo[1] * sc, lo[2] * sc, 1)
            O = (O[0] + s, O[1] + 2 * s)
            su = _P(ud[0], ud[1], ud[2], 1)
            sv = _P(vd[0], vd[1], vd[2], 1)
            Au = (su[0] * Lu * sc / (u1 - u0), su[1] * Lu * sc / (u1 - u0))
            Bv = (sv[0] * Lv * sc / (v1 - v0), sv[1] * Lv * sc / (v1 - v0))
            det = Au[0] * Bv[1] - Bv[0] * Au[1]
            if abs(det) < 1e-9:
                continue
            m00, m01, m10, m11 = Bv[1] / det, -Bv[0] / det, -Au[1] / det, Au[0] / det
            W = tex.width / 16
            data = (m00 * W, m01 * W, (u0 - m00 * O[0] - m01 * O[1]) * W,
                    m10 * W, m11 * W, (v0 - m10 * O[0] - m11 * O[1]) * W)
            face = tex.transform((2 * s, 3 * s), Image.AFFINE, data, resample=Image.NEAREST)
            sh = SHADE[d]
            if tinted:
                mul = tuple(int(255 * sh * c / 255) for c in tint)
            else:
                mul = (int(255 * sh),) * 3
            rgb = ImageChops.multiply(face.convert('RGB'), Image.new('RGB', face.size, mul))
            mask = Image.new('L', face.size, 0)
            ImageDraw.Draw(mask).polygon(pts, fill=255, outline=255)
            mask = ImageChops.multiply(mask, face.getchannel('A'))
            if name.endswith('water'):
                mask = mask.point(lambda v: v * 3 // 4)
            img.paste(rgb, (0, 0), mask)
    _sprites[key] = img
    return img


def _flat_box(d, f, t_, c, s):
    sc = s / 16
    for dname, quad in (('east', [(t_[0], f[1], f[2]), (t_[0], f[1], t_[2]), (t_[0], t_[1], t_[2]), (t_[0], t_[1], f[2])]),
                        ('south', [(f[0], f[1], t_[2]), (t_[0], f[1], t_[2]), (t_[0], t_[1], t_[2]), (f[0], t_[1], t_[2])]),
                        ('up', [(f[0], t_[1], f[2]), (t_[0], t_[1], f[2]), (t_[0], t_[1], t_[2]), (f[0], t_[1], t_[2])])):
        pts = [(_P(x * sc, y * sc, z * sc, 1)[0] + s, _P(x * sc, y * sc, z * sc, 1)[1] + 2 * s) for x, y, z in quad]
        d.polygon(pts, fill=tuple(int(v * SHADE[dname]) for v in c))


def avg_colour(k):
    """Mean colour of the top face (plans and fallbacks)."""
    if k in _avg:
        return _avg[k]
    c = None
    if A.jar is not None:
        bx = state_elements(k)
        if bx:
            for f, t_, faces in sorted(bx, key=lambda b: -b[1][1]):
                fc = faces.get('up') or faces.get('south') or faces.get('east')
                if fc:
                    im = fc[0].convert('RGBA').resize((1, 1), Image.BILINEAR)
                    r, g, b, a = im.getpixel((0, 0))
                    if fc[4]:
                        tn = _tint(parse_state(k)[0])
                        r, g, b = r * tn[0] // 255, g * tn[1] // 255, b * tn[2] // 255
                    c = (r, g, b)
                    break
    _avg[k] = c or colour(k)
    return _avg[k]


_full = {}


def full_cube(k):
    """Opaque full cube: hides whatever is behind it."""
    if k is None or k == 'air':
        return False
    if k in _full:
        return _full[k]
    r = False
    if A.jar is not None:
        name = parse_state(k)[0]
        bx = state_elements(k)
        if bx and len(bx) == 1 and bx[0][0] == (0, 0, 0) and bx[0][1] == (16, 16, 16) and not any(
                w in name for w in ('glass', 'leaves', 'ice', 'water', 'lava', 'slime', 'honey', 'spawner', 'scaffold')):
            r = all(fc[0].getchannel('A').getextrema()[0] == 255 for fc in bx[0][2].values())
    else:
        r = is_opaque(k)
    _full[k] = r
    return r


CW = {'north': 'east', 'east': 'south', 'south': 'west', 'west': 'north'}


def rot_state(k, r):
    """Rotate a state r quarter turns clockwise (the renderer's view rotation)."""
    if not r or '|' not in k:
        return k
    name, pr = k.split('|', 1)
    props = dict(kv.split('=', 1) for kv in pr.split(','))
    for _ in range(r % 4):
        np_ = dict(props)
        for d in CW:
            if d in props:
                np_[CW[d]] = props[d]
        if props.get('facing') in CW:
            np_['facing'] = CW[props['facing']]
        if props.get('axis') in ('x', 'z'):
            np_['axis'] = 'z' if props['axis'] == 'x' else 'x'
        if 'rotation' in props:
            np_['rotation'] = str((int(props['rotation']) + 4) % 16)
        props = np_
    return name + '|' + ','.join(f'{a}={b}' for a, b in props.items())


def render(t, rot=0, ymax=None, ymin=0, scale=None, maxw=900, skip_skirt=True, xcut=None, bg=(22, 20, 28)):
    sx, sz = t.sx, t.sz
    blocks = {}
    for (x, y, z), k in t.b.items():
        if k == 'air' or k.startswith('structure_void') or k.startswith('jigsaw') or k.startswith('cave_air'):
            continue
        if skip_skirt and (x, y, z) in t.skirt:
            continue
        if ymax is not None and y > ymax:
            continue
        if y < ymin or (xcut is not None and x > xcut):
            continue
        a, b_, w_ = x, z, sz
        for i in range(rot):
            a, b_ = w_ - 1 - b_, a
            w_ = sx if i % 2 == 0 else sz
        blocks[(a, y, b_)] = rot_state(k, rot)
    if rot % 2:
        sx, sz = sz, sx
    if not blocks:
        return Image.new('RGB', (64, 64), bg)
    H = max(p[1] for p in blocks) + 1
    s = scale or max(2, min(16, int(maxw / (sx + sz))))
    s -= s % 2
    s = max(2, s)
    w = (sx + sz) * s + 4
    h = int((sx + sz) * s / 2 + H * s) + 8 + s
    img = Image.new('RGBA', (w, h), bg + (255,))
    ox = sz * s + 2
    oy = H * s + 4 + s
    order = sorted(blocks, key=lambda p: (p[0] + p[2] + p[1], p[1]))
    for p in order:
        x, y, z = p
        k = blocks[p]
        if full_cube(blocks.get((x + 1, y, z))) and full_cube(blocks.get((x, y, z + 1))) and full_cube(blocks.get((x, y + 1, z))):
            continue
        if k.startswith('water') or k.startswith('minecraft:water'):
            if blocks.get((x, y + 1, z), '').startswith('water') and blocks.get((x + 1, y, z), 'water').startswith(('water', 'stone')) and blocks.get((x, y, z + 1), 'water').startswith('water'):
                continue
        sp = sprite(k, s)
        px = ox + (x - z) * s
        py = oy + (x + z) * s // 2 - y * s
        img.alpha_composite(sp, (int(px - s), int(py - 2 * s)))
    return img.convert('RGB')


def plan(t, y, depth=6, s=6):
    """Top-down cut at floor level y: walls (solid at y+1..y+2) dark, floors and furniture in colour."""
    img = Image.new('RGB', (t.sx * s, t.sz * s), (22, 20, 28))
    dr = ImageDraw.Draw(img)
    for x in range(t.sx):
        for z in range(t.sz):
            for d in range(-2, depth):
                yy = y - d
                k = t.b.get((x, yy, z))
                if k and k != 'air' and (x, yy, z) not in t.skirt:
                    c = avg_colour(k)
                    f = 1 - max(d, 0) * .1
                    if d < 0 and full_cube(k):
                        f = .45
                    elif d < 0:
                        f = 1.1
                    dr.rectangle([x * s, z * s, x * s + s - 1, z * s + s - 1], fill=tuple(min(255, int(v * f)) for v in c))
                    break
    return img


def label(img, text):
    d = ImageDraw.Draw(img)
    try:
        f = ImageFont.truetype('arial.ttf', 16)
    except Exception:
        f = ImageFont.load_default()
    d.rectangle([0, 0, 8 + len(text) * 9, 22], fill=(0, 0, 0))
    d.text((4, 2), text, fill=(240, 230, 220), font=f)
    return img


def review(t, cuts):
    """Close-ups in SCRATCH2 (SE/NW views, cut-aways, floor plans); returns the gallery tile."""
    SCRATCH2.mkdir(parents=True, exist_ok=True)
    big = 1500
    y0 = max(0, t.G - 2)
    se = render(t, 0, maxw=big, ymin=y0)
    label(se, f'{t.id} SE').save(SCRATCH2 / f'{t.id}_1se.png')
    label(render(t, 2, maxw=big, ymin=y0), f'{t.id} NW').save(SCRATCH2 / f'{t.id}_2nw.png')
    for c in cuts:
        label(render(t, 1, ymax=c, maxw=big), f'{t.id} cut y<={c} (NE)').save(SCRATCH2 / f'{t.id}_3cut{c:02d}.png')
    s = max(4, min(10, 900 // max(t.sx, t.sz)))
    plans = [label(plan(t, c, s=s), f'plan y={c}') for c in cuts]
    if plans:
        Wp = sum(p.width for p in plans) + 6 * len(plans)
        sheet = Image.new('RGB', (Wp, max(p.height for p in plans)), (12, 10, 14))
        x = 0
        for p in plans:
            sheet.paste(p, (x, 0))
            x += p.width + 6
        sheet.save(SCRATCH2 / f'{t.id}_4plans.png')
    return render(t, 0, maxw=1100, ymin=y0)



# ---------------------------------------------------------------- materials
GLOOM = n('gloom_bricks')
GLOOM_S = n('gloom_brick')
FROST = n('frost_tiles')
FROST_S = n('frost_tile')
AMBER = n('amber_masonry')
SUN = n('sun_tiles')
SUN_S = n('sun_tile')
RIME = n('rimewood_planks')
RIME_S = n('rimewood')
RIME_LOG = n('rimewood_log')
VPANE = n('vesper_stained_glass_pane')
VGLASS = n('vesper_stained_glass')
FPANE = n('frost_stained_glass_pane')
FGLASS = n('frost_stained_glass')
DPANE = n('dawn_stained_glass_pane')
DGLASS = n('dawn_stained_glass')
TRACERY = n('vesper_tracery')
VELVET = n('oxblood_velvet')
GILD = n('gilded_trim')
FUR = n('fur_block')


class Line:
    """A bloodline's signature set: masonry, glass, coloured light and banners (see tools/palette.py)."""
    def __init__(s, id):
        s.id = id
        s.bricks = n(id + '_bricks')
        s.brick = n(id + '_brick')          # stairs/slab base: stairs(L.brick, ...), slab(L.brick)
        s.glass = n(id + '_stained_glass')
        s.pane = n(id + '_stained_glass_pane')
        s.colour = palette.LINES[id]

    def lantern(s, facing='north'):
        return prop(s.id + '_lantern', facing)

    def banner(s, facing):
        """Wall banner; facing points away from the wall it hangs on."""
        return prop(s.id + '_banner', facing)


L = {k: Line(k) for k in palette.LINES}


def windows(t, axis, fixed, u1, u2, ys, h, glass, step=4, out=0, frame=None, w=1, skip=()):
    for u in range(u1 + 2, u2 - 1, step):
        if u in skip:
            continue
        for y in ys:
            t.lancet(axis, fixed, u, y, h, glass, w, frame, out)


def lamp_post(t, x, y, z, wall='polished_blackstone_wall', head=None, h=3):
    head = head or L['vesper'].lantern('north')
    t.fill(x, y, z, x, y + h - 1, z, wall)
    t.put(x, y + h, z, head)


def tree(t, x, y, z, h, log='dark_oak_log', leaf='dark_oak', r=3, dead=False):
    t.fill(x, y, z, x, y + h - 1, z, log)
    if dead:
        for i, (dx, dz) in enumerate([(1, 0), (-1, 0), (0, 1), (0, -1)]):
            yy = y + h - 2 - i % 2
            t.put(x + dx, yy, z + dz, st(log, axis='x' if dx else 'z'))
            t.put(x + 2 * dx, yy + 1, z + 2 * dz, st(log, axis='x' if dx else 'z'))
        return
    for yy in range(y + h - r, y + h + 2):
        rr = r if yy < y + h else r - 1 if yy == y + h else 1
        for dx in range(-rr, rr + 1):
            for dz in range(-rr, rr + 1):
                if dx * dx + dz * dz <= rr * rr + 1 and t.r.random() < .9:
                    t.soft(x + dx, yy, z + dz, leaves(leaf))


def grave(t, x, y, z, facing='south', mat='polished_blackstone_wall', lit=False):
    t.put(x, y + 1, z, mat)
    t.put(x, y + 2, z, slab('polished_blackstone_brick'))
    dx, dz = DIRS[facing]
    t.put(x + dx, y, z + dz, 'coarse_dirt')
    t.put(x + 2 * dx, y, z + 2 * dz, 'podzol')
    if lit:
        t.put(x + dx, y + 1, z + dz, candle('black', 1, True))


# ================================================================ architectural kit
# Mixes (weighted block lists) give every surface 3-5 related blocks; the helpers below add depth
# (plinths, string courses, cornices, pilasters, buttresses, flying buttresses), roof furniture
# (dormers, pinnacles, chimneys, gargoyles), room furnishing and landscaping.
MIX = {
    'stone': [('stone_bricks', 46), ('cracked_stone_bricks', 12), ('mossy_stone_bricks', 8), ('tuff_bricks', 10), ('polished_andesite', 4), ('andesite', 3)],
    'deep': [('deepslate_bricks', 44), ('cracked_deepslate_bricks', 14), ('deepslate_tiles', 16), ('polished_deepslate', 8), ('cracked_deepslate_tiles', 6)],
    'black': [('polished_blackstone_bricks', 50), ('cracked_polished_blackstone_bricks', 16), ('blackstone', 8), ('polished_blackstone', 10), ('gilded_blackstone', 1)],
    'nether': [('nether_bricks', 46), ('cracked_nether_bricks', 14), ('red_nether_bricks', 10), ('chiseled_nether_bricks', 2)],
    'rednether': [('red_nether_bricks', 50), ('nether_bricks', 12), ('cracked_nether_bricks', 6)],
    'quartz': [('quartz_bricks', 40), ('quartz_block', 20), ('smooth_quartz', 12), ('calcite', 10), ('polished_diorite', 4)],
    'sand': [('sandstone', 30), ('cut_sandstone', 26), ('smooth_sandstone', 18), ('chiseled_sandstone', 2)],
    'end': [('end_stone_bricks', 50), ('end_stone', 10), ('purpur_block', 4)],
    'purpur': [('purpur_block', 50), ('purpur_pillar', 6), ('end_stone_bricks', 6)],
    'tuff': [('tuff_bricks', 40), ('polished_tuff', 14), ('tuff', 10), ('chiseled_tuff_bricks', 2), ('cobbled_deepslate', 6)],
    'mossy': [('mossy_stone_bricks', 30), ('stone_bricks', 20), ('cracked_stone_bricks', 14), ('mossy_cobblestone', 10), ('cobblestone', 6)],
    'brick': [('bricks', 50), ('mud_bricks', 8), ('granite', 2), ('packed_mud', 3)],
    'roof_deep': [('deepslate_tile', 80), ('deepslate_brick', 10), ('polished_deepslate', 3)],
    'roof_black': [('blackstone', 30), ('polished_blackstone_brick', 30), ('polished_blackstone', 14)],
    'roof_nether': [('nether_brick', 50), ('red_nether_brick', 16)],
    'roof_spruce': [('spruce', 60), ('dark_oak', 16), ('mangrove', 4)],
    'roof_copper': [('oxidized_cut_copper', 50), ('weathered_cut_copper', 16), ('exposed_cut_copper', 4)],
}


def mixf(m, r=None):
    """A callable that picks from MIX[m] (or a list of (block, weight))."""
    lst = MIX[m] if isinstance(m, str) else m
    ks, ws = [k for k, _ in lst], [w for _, w in lst]
    return lambda x, y, z: (r or _R).choices(ks, ws)[0]


_R = random.Random(7)


def retex(t, box, src, mix, moss=None, ground=None):
    """Replace every block named src (any states kept) inside box with a weighted mix.
    moss: extra mix used near ground (weathering gradient over 4 blocks)."""
    x1, y1, z1, x2, y2, z2 = box
    names = (src,) if isinstance(src, str) else tuple(src)
    lst = MIX[mix] if isinstance(mix, str) else mix
    ks, ws = [k for k, _ in lst], [w for _, w in lst]
    ml = (MIX[moss] if isinstance(moss, str) else moss) if moss else None
    for (x, y, z), k in list(t.b.items()):
        if not (x1 <= x <= x2 and y1 <= y <= y2 and z1 <= z <= z2) or (x, y, z) in t.skirt:
            continue
        if k.split('|')[0] in names:
            if ml and ground is not None and y - ground < 4 and t.r.random() < .45 * (1 - (y - ground) / 4):
                t.b[(x, y, z)] = t.r.choices([a for a, _ in ml], [b for _, b in ml])[0]
            else:
                t.b[(x, y, z)] = t.r.choices(ks, ws)[0]


def retex_shapes(t, box, base, alts):
    """Swap the material of stairs/slabs/walls made of base for alternatives (props kept)."""
    x1, y1, z1, x2, y2, z2 = box
    for (x, y, z), k in list(t.b.items()):
        if not (x1 <= x <= x2 and y1 <= y <= y2 and z1 <= z <= z2):
            continue
        name, _, pr = k.partition('|')
        for suf in ('_stairs', '_slab', '_wall'):
            if name == base + suf:
                alt = t.r.choices([a for a, _ in alts], [w for _, w in alts])[0]
                if A.blockstate((alt if ':' in alt else 'minecraft:' + alt) + suf) or A.jar is None:
                    t.b[(x, y, z)] = alt + suf + ('|' + pr if pr else '')
                break


def solid_at(t, x, y, z):
    k = t.b.get((x, y, z))
    return k is not None and k != 'air' and (x, y, z) not in t.skirt and full_cube(k)


def rect_edge(x1, z1, x2, z2):
    """Edge cells with their outward direction (corners excluded) and the four corners."""
    edge = []
    for x in range(x1 + 1, x2):
        edge.append((x, z1, 'north'))
        edge.append((x, z2, 'south'))
    for z in range(z1 + 1, z2):
        edge.append((x1, z, 'west'))
        edge.append((x2, z, 'east'))
    return edge, [(x1, z1, 'north', 'west'), (x2, z1, 'north', 'east'), (x1, z2, 'south', 'west'), (x2, z2, 'south', 'east')]


def ring_trim(t, x1, z1, x2, z2, y, sbase, half='top', corner=None, need_wall=True, every=1):
    """Outward stairs around a rectangle at height y: half='top' cornice/string course, 'bottom' plinth.
    Only placed in front of solid wall and into empty cells."""
    edge, corners = rect_edge(x1, z1, x2, z2)
    for x, z, o in edge:
        dx, dz = DIRS[o]
        if need_wall and not solid_at(t, x, y, z):
            continue
        if ((x + z) % every):
            continue
        t.soft(x + dx, y, z + dz, stairs(sbase, OPP[o], half))
    for x, z, o1, o2 in corners:
        if corner and (not need_wall or solid_at(t, x, y, z)):
            t.soft(x + DIRS[o1][0] + DIRS[o2][0], y, z + DIRS[o1][1] + DIRS[o2][1], corner)
            t.soft(x + DIRS[o1][0], y, z + DIRS[o1][1], corner)
            t.soft(x + DIRS[o2][0], y, z + DIRS[o2][1], corner)


def band(t, x1, z1, x2, z2, y, mat):
    """In-plane course: replaces wall blocks (not openings) on the perimeter at height y."""
    edge, corners = rect_edge(x1, z1, x2, z2)
    for x, z, *_ in edge + corners:
        if solid_at(t, x, y, z):
            t.put(x, y, z, mat)


def pilasters(t, x1, z1, x2, z2, y0, y1, step, mat, sbase, start=0, skip=None, depth=1):
    """Pilasters/shallow buttresses standing out from the wall every `step` blocks, capped with stairs."""
    edge, corners = rect_edge(x1, z1, x2, z2)
    for x, z, o in edge:
        u = (x - x1) if o in ('north', 'south') else (z - z1)
        if (u - start) % step:
            continue
        if skip and skip(x, z, o):
            continue
        dx, dz = DIRS[o]
        ok = True
        for y in range(y0, y1 + 1):
            if t.at(x + dx, y, z + dz) not in (None, 'air') and (x + dx, y, z + dz) not in t.skirt:
                ok = False
            w = t.at(x, y, z)
            if w is None or w == 'air' or any(q in w for q in ('glass', 'pane', 'door', 'bars')):
                ok = False
        if not ok:
            continue
        for k in range(1, depth + 1):
            top = y1 - (k - 1) * 3
            t.fill(x + dx * k, y0, z + dz * k, x + dx * k, top, z + dz * k, mat)
            t.put(x + dx * k, top + 1, z + dz * k, stairs(sbase, OPP[o]))
        t.put(x + dx, y0, z + dz, mat)
    for x, z, o1, o2 in corners:
        if skip and skip(x, z, o1):
            continue
        for o in (o1, o2):
            dx, dz = DIRS[o]
            if t.at(x + dx, y0, z + dz) in (None, 'air'):
                t.fill(x + dx, y0, z + dz, x + dx, y1, z + dz, mat)
                t.put(x + dx, y1 + 1, z + dz, stairs(sbase, OPP[o]))


def buttress(t, x, z, o, y0, h, mat, sbase, depth=3, pin=None):
    """Stepped buttress against the wall cell (x, z) projecting toward o."""
    dx, dz = DIRS[o]
    for k in range(1, depth + 1):
        top = y0 + h - 1 - (k - 1) * max(2, h // (depth + 1))
        t.fill(x + dx * k, y0, z + dz * k, x + dx * k, top, z + dz * k, mat)
        t.put(x + dx * k, top + 1, z + dz * k, stairs(sbase, OPP[o]))
    if pin:
        t.put(x + dx, y0 + h + 1, z + dz, pin)


def flyer(t, x, z, o, wall_y, D, pier_h, y0, mat, sbase, pin_wall, pin_top='lightning_rod'):
    """Flying buttress: a free pier D blocks out from wall cell (x, z), an arched strut rising to wall_y, a pinnacle."""
    dx, dz = DIRS[o]
    px, pz = x + dx * D, z + dz * D
    t.fill(px, y0, pz, px, y0 + pier_h, pz, mat)
    for k in (-1, 1):
        if o in ('north', 'south'):
            t.put(px + k, y0, pz, stairs(sbase, 'east' if k < 0 else 'west'))
        else:
            t.put(px, y0, pz + k, stairs(sbase, 'south' if k < 0 else 'north'))
    t.put(px + dx, y0, pz + dz, stairs(sbase, OPP[o]))
    t.put(px, y0 + pier_h + 1, pz, pin_wall)
    t.put(px, y0 + pier_h + 2, pz, pin_wall)
    t.put(px, y0 + pier_h + 3, pz, pin_top)
    # strut: rises one per step from the pier toward the wall
    rise = wall_y - (y0 + pier_h)
    n_ = D - 1
    for i in range(1, D):
        y = y0 + pier_h - 1 + round(i * rise / max(n_, 1))
        cx, cz = px - dx * i, pz - dz * i
        t.put(cx, y, cz, mat)
        t.put(cx, y + 1, cz, stairs(sbase, OPP[o]))
        t.soft(cx, y - 1, cz, stairs(sbase, o, 'top'))


def pinnacle(t, x, y, z, wall, top='lightning_rod', h=2, base=None):
    if base:
        t.put(x, y, z, base)
        y += 1
    for i in range(h):
        t.put(x, y + i, z, wall)
    for i, k in enumerate(top if isinstance(top, (list, tuple)) else [top]):
        t.put(x, y + h + i, z, k)


def crenel(t, x1, z1, x2, z2, y, merlon, gap_slab=None):
    edge, corners = rect_edge(x1, z1, x2, z2)
    for x, z, *_ in edge + corners:
        if (x + z) % 2 == 0 or (x, z) in [(c[0], c[1]) for c in corners]:
            t.put(x, y, z, merlon)
        elif gap_slab:
            t.put(x, y, z, gap_slab)


def corbel_ring(t, x1, z1, x2, z2, y, sbase, floor=None):
    """Machicolation: a wall-walk one block out carried on upside-down stairs."""
    edge, corners = rect_edge(x1 - 1, z1 - 1, x2 + 1, z2 + 1)
    for x, z, o in edge:
        t.soft(x, y, z, stairs(sbase, OPP[o], 'top'))
        if floor:
            t.put(x, y + 1, z, floor)
    if floor:
        for x, z, *_ in corners:
            t.put(x, y + 1, z, floor)


def dormer(t, axis, side, u, front, yb, roof, wall, glass, depth=3, cap=None):
    """Gabled dormer on a roof slope. axis: main ridge axis; side: direction the dormer faces;
    u: centre along the ridge; front: coordinate of its face across the ridge; yb: sill height."""
    dx, dz = DIRS[side]
    def P(w, b):
        return (u + w, front - dz * b) if axis == 'x' else (front - dx * b, u + w)
    across = (('east', 'west') if axis == 'x' else ('south', 'north'))
    for w in (-1, 0, 1):
        for y in range(yb - 1, yb + 3):
            X, Z = P(w, 0)
            t.put(X, y, Z, glass if w == 0 and yb <= y < yb + 2 else wall)
        for b in range(1, depth + 1):
            X, Z = P(w, b)
            for y in range(yb, yb + 3):
                t.put(X, y, Z, 'air' if w == 0 else wall)
    X, Z = P(0, -1)
    t.soft(X, yb - 1, Z, stairs(roof, OPP[side], 'top'))
    for b in range(-1, depth + 2):
        for w in (-2, -1, 0, 1, 2):
            X, Z = P(w, b)
            if abs(w) == 2:
                t.put(X, yb + 3, Z, stairs(roof, across[0] if w < 0 else across[1]))
            elif abs(w) == 1:
                t.put(X, yb + 4, Z, stairs(roof, across[0] if w < 0 else across[1]))
                if b >= 0:
                    t.put(X, yb + 3, Z, wall)
                else:
                    t.put(X, yb + 3, Z, stairs(roof, across[1] if w < 0 else across[0], 'top'))
            else:
                t.put(X, yb + 5, Z, slab(roof))
                t.put(X, yb + 4, Z, wall if b >= 0 else stairs(roof, OPP[side], 'top'))
                if b >= 0:
                    t.put(X, yb + 3, Z, wall)
    if cap:
        X, Z = P(0, 0)
        t.put(X, yb + 6, Z, cap)


def chimney(t, x, z, y0, y1, mat, cap_slab, pots=2):
    t.fill(x, y0, z, x + 1, y1, z + 1, mat)
    ring_trim(t, x, z, x + 1, z + 1, y1 - 1, stair_base(cap_slab.split('|')[0].replace('_slab', 's')) or 'stone_brick', 'top', need_wall=False)
    t.fill(x, y1 + 1, z, x + 1, y1 + 1, z + 1, cap_slab)
    for i, (a, b) in enumerate([(x, z), (x + 1, z + 1)][:pots]):
        t.put(a, y1 + 1, b, 'decorated_pot|facing=north' if i else 'campfire|lit=false,signal_fire=false')


def gargoyle(t, x, y, z, facing):
    t.put(x, y, z, prop('bat_gargoyle', facing))


def blood_brazier(t, x, y, z, base=None):
    if base:
        t.put(x, y, z, base)
        y += 1
    t.put(x, y, z, n('blood_brazier'))


def brazier(t, x, y, z, base='polished_blackstone_bricks', fire='campfire|lit=true', soul=False):
    t.put(x, y, z, base)
    t.put(x, y + 1, z, 'soul_campfire|lit=true' if soul else fire)


def crimson_gate(t, x, y, z, axis='x', ruined=False, braziers=True, dais=None, steps=None, inside='air'):
    """A Crimson Gate frame (4 wide, 5 tall, profane obsidian) with its two blood braziers.
    (x, y, z) is the lower-left inner corner (the first portal cell), like Gate.raise."""
    def P(h, yy, d=0):
        return (x + h, y + yy, z + d) if axis == 'x' else (x + d, y + yy, z + h)
    if dais:
        for h in range(-3, 5):
            for d in range(-2, 3):
                t.put(*P(h, -1, d), dais)
        if steps:
            for h in range(-3, 5):
                for d, f in ((-3, None), (3, None)):
                    p_ = P(h, -1, d)
                    face = ('south' if d < 0 else 'north') if axis == 'x' else ('east' if d < 0 else 'west')
                    t.soft(p_[0], p_[1], p_[2], stairs(steps, face))
    for h in range(-1, 3):
        for yy in range(-1, 4):
            edge = h in (-1, 2) or yy in (-1, 3)
            p_ = P(h, yy)
            if edge:
                if ruined and t.r.random() < .3 and yy > 0:
                    t.put(*p_, inside)
                    q = P(h + t.r.choice((-2, 3)), -1, t.r.choice((-2, -1, 1, 2)))
                    t.put(q[0], q[1] + 1, q[2], t.r.choice([n('profane_obsidian'), 'crying_obsidian', 'obsidian']))
                else:
                    t.put(*p_, n('profane_obsidian') if not ruined or t.r.random() < .75 else 'crying_obsidian')
            else:
                t.put(*p_, inside)
    if braziers:
        for h in (-2, 3):
            t.put(*P(h, 0, 1), n('blood_brazier'))
    # obsidian horns on the lintel
    if not ruined:
        t.put(*P(-1, 4), n('profane_obsidian'))
        t.put(*P(2, 4), n('profane_obsidian'))
        t.put(*P(-1, 5), 'crying_obsidian')
        t.put(*P(2, 5), 'crying_obsidian')


def bed(t, x, y, z, facing, color='red'):
    """Foot at (x, z), head one block toward facing."""
    dx, dz = DIRS[facing]
    t.put(x, y, z, f'{color}_bed|facing={facing},part=foot')
    t.put(x + dx, y, z + dz, f'{color}_bed|facing={facing},part=head')


def rug(t, x1, z1, x2, z2, y, color, border=None):
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            edge = x in (x1, x2) or z in (z1, z2)
            t.put(x, y, z, f'{border if edge and border else color}_carpet')


def shelves(t, axis, fixed, u1, u2, y, h, facing, candles=True):
    """A wall of bookshelves with chiseled shelves and candles; facing points into the room."""
    for u in range(u1, u2 + 1):
        for yy in range(y, y + h):
            k = 'chiseled_bookshelf|facing=' + facing if t.r.random() < .18 else 'bookshelf'
            t.put(*t.wp(axis, fixed, u, yy), k)
        if candles and (u - u1) % 3 == 1:
            t.put(*t.wp(axis, fixed, u, y + h), candle(t.r.choice(['white', 'black', 'red', '']), t.r.randint(1, 3), True))


def table(t, x, y, z, top='spruce_slab|type=top', chairs=None, on=None):
    """A slab-topped table on a fence leg with chairs around."""
    t.put(x, y, z, top if '|' in top else top)
    if on:
        t.put(x, y + 1, z, on)
    for f in (chairs or []):
        dx, dz = DIRS[f]
        t.put(x + dx, y, z + dz, prop('velvet_chair', OPP[f]))


def fireplace(t, axis, fixed, c, y, inward, mat='polished_blackstone_bricks', sbase='polished_blackstone_brick', top=None):
    """Hearth set into a wall: firebox, mantel shelf with candles, chimney breast up to `top`."""
    dx, dz = DIRS[inward]
    for du in (-2, -1, 0, 1, 2):
        for yy in range(y, y + 5):
            X, Y, Z = t.wp(axis, fixed, c + du, yy)
            t.put(X, Y, Z, mat)
    for du in (-1, 0, 1):
        X, Y, Z = t.wp(axis, fixed, c + du, y)
        t.put(X, Y, Z, 'air' if du else 'campfire|lit=true')
        t.put(X, Y + 1, Z, 'air')
        t.put(X + dx, Y, Z + dz, 'iron_bars' if du else 'air')
    X, Y, Z = t.wp(axis, fixed, c, y)
    t.put(X, Y - 1, Z, 'netherrack')
    for du in (-2, -1, 0, 1, 2):
        X, Y, Z = t.wp(axis, fixed, c + du, y + 2)
        t.put(X + dx, Y, Z + dz, stairs(sbase, OPP[inward], 'top'))
        if du in (-2, 2):
            t.put(X + dx, Y + 1, Z + dz, candle('red', 3, True))
        if du == 0:
            t.put(X + dx, Y + 1, Z + dz, 'decorated_pot|facing=' + inward)
    if top:
        X, Y, Z = t.wp(axis, fixed, c, y)
        t.fill(X, y + 5, Z, X, top, Z, mat)


def bush(t, x, y, z, leaf='dark_oak', r=1.4):
    R = int(r) + 1
    for dx in range(-R, R + 1):
        for dz in range(-R, R + 1):
            for dy in range(0, R + 1):
                if dx * dx + dz * dz + (dy * 1.6) ** 2 <= r * r + .3 and t.r.random() < .92:
                    t.soft(x + dx, y + dy, z + dz, leaves(leaf))


def hedge(t, x1, z1, x2, z2, y, leaf='spruce', h=1):
    for x in range(min(x1, x2), max(x1, x2) + 1):
        for z in range(min(z1, z2), max(z1, z2) + 1):
            for yy in range(y, y + h):
                t.soft(x, yy, z, leaves(leaf))


def rubble(t, x, y, z, r, mats):
    R = int(r) + 1
    for dx in range(-R, R + 1):
        for dz in range(-R, R + 1):
            d = math.hypot(dx, dz)
            if d <= r and t.r.random() < .7 - d / (r + 1) * .4:
                k = t.r.choice(mats)
                t.soft(x + dx, y, z + dz, k)
                if d < r * .4 and t.r.random() < .4:
                    t.soft(x + dx, y + 1, z + dz, t.r.choice([m for m in mats if 'slab' in m or 'stairs' in m] or mats))


def scatter(t, x1, z1, x2, z2, y, items, p=.1, on=None):
    """Plants and pebbles on the ground layer y (only on given ground blocks, only into empty cells)."""
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            g = t.at(x, y, z)
            if g is None or (on and g.split('|')[0] not in on):
                continue
            if t.at(x, y + 1, z) not in (None, 'air'):
                continue
            if t.r.random() < p:
                k = t.r.choice(items)
                if k.endswith('|upper'):
                    base = k[:-6]
                    if t.at(x, y + 2, z) in (None, 'air'):
                        t.put(x, y + 1, z, base + '|half=lower')
                        t.put(x, y + 2, z, base + '|half=upper')
                else:
                    t.put(x, y + 1, z, k)


def path(t, pts, y, w, mats, jitter=.25):
    """Paving along a polyline: w is the half-width; mats a weighted list or MIX key."""
    lst = MIX[mats] if isinstance(mats, str) else mats
    ks, ws = [k for k, _ in lst], [b for _, b in lst]
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        L_ = max(abs(bx - ax), abs(bz - az), 1)
        for i in range(L_ + 1):
            cx, cz = ax + (bx - ax) * i / L_, az + (bz - az) * i / L_
            for dx in range(-w - 1, w + 2):
                for dz in range(-w - 1, w + 2):
                    if math.hypot(dx, dz) <= w + t.r.random() * jitter * 2:
                        t.put(round(cx + dx), y, round(cz + dz), t.r.choices(ks, ws)[0])


def ruin_wall(t, x1, z1, x2, z2, y0, h, mix, debris=True):
    lst = MIX[mix] if isinstance(mix, str) else mix
    ks, ws = [k for k, _ in lst], [b for _, b in lst]
    L_ = max(abs(x2 - x1), abs(z2 - z1), 1)
    for i in range(L_ + 1):
        x, z = round(x1 + (x2 - x1) * i / L_), round(z1 + (z2 - z1) * i / L_)
        hh = max(0, int(h * (.35 + .65 * abs(math.sin(i * .7 + x1))) - t.r.random() * 2))
        for y in range(y0, y0 + hh):
            t.put(x, y, z, t.r.choices(ks, ws)[0])
        if debris and t.r.random() < .4:
            t.soft(x + t.r.choice((-1, 1)), y0, z + t.r.choice((-1, 1)), t.r.choices(ks, ws)[0])


def tomb(t, x, y, z, facing='south', style=None, stone='polished_blackstone', lit=False, flower=None):
    """A grave with a headstone at (x, z) and the plot running toward facing."""
    style = style if style is not None else t.r.randrange(5)
    dx, dz = DIRS[facing]
    wall = {'polished_blackstone': 'polished_blackstone_wall', 'stone_brick': 'stone_brick_wall', 'mossy_stone_brick': 'mossy_stone_brick_wall',
            'cobbled_deepslate': 'cobbled_deepslate_wall', 'deepslate_brick': 'deepslate_brick_wall', 'tuff_brick': 'tuff_brick_wall',
            'andesite': 'andesite_wall', 'sandstone': 'sandstone_wall', 'quartz': 'quartz_slab'}.get(stone, stone + '_wall')
    sb = stone if stone != 'quartz' else 'quartz'
    if style == 0:      # rounded headstone
        t.put(x, y + 1, z, wall)
        t.put(x, y + 2, z, slab(sb))
    elif style == 1:    # cross
        t.put(x, y + 1, z, wall)
        t.put(x, y + 2, z, wall)
        t.put(x, y + 3, z, slab(sb))
        side = 'east' if facing in ('north', 'south') else 'south'
        sx, sz = DIRS[side]
        t.put(x + sx, y + 2, z + sz, stairs(sb, side, 'top'))
        t.put(x - sx, y + 2, z - sz, stairs(sb, OPP[side], 'top'))
    elif style == 2:    # obelisk
        t.put(x, y + 1, z, {'quartz': 'quartz_bricks', 'polished_blackstone': 'chiseled_polished_blackstone'}.get(stone, stone + 's' if stone.endswith('brick') else stone))
        t.put(x, y + 2, z, wall)
        t.put(x, y + 3, z, 'lightning_rod' if t.r.random() < .5 else candle('black', 1, lit))
    elif style == 3:    # ledger slab with candles
        t.put(x + dx, y + 1, z + dz, slab(sb))
        t.put(x + 2 * dx, y + 1, z + 2 * dz, slab(sb))
        t.put(x, y + 1, z, stairs(sb, OPP[facing]))
    else:               # iron crucifix
        t.put(x, y + 1, z, prop('iron_crucifix', facing))
    t.put(x + dx, y, z + dz, t.r.choice(['coarse_dirt', 'podzol', 'rooted_dirt']))
    t.put(x + 2 * dx, y, z + 2 * dz, t.r.choice(['coarse_dirt', 'podzol', 'dirt']))
    if lit and style != 3:
        t.soft(x + dx, y + 1, z + dz, candle(t.r.choice(['black', 'red', 'white']), t.r.randint(1, 3), True))
    elif flower and t.r.random() < .6:
        t.soft(x + 2 * dx, y + 1, z + 2 * dz, flower)


def tree2(t, x, y, z, h, log='dark_oak_log', leaf='dark_oak', r=3.0, dead=False, branches=4, wood=None):
    """A gnarled tree: trunk with a slight lean, branches and several leaf blobs (or bare when dead)."""
    wood = wood or log
    lx, lz = t.r.choice([(0, 0), (1, 0), (0, 1), (-1, 0), (0, -1)])
    cx, cz = x, z
    for i in range(h):
        t.put(cx, y + i, cz, log)
        if i == h // 2 and (lx or lz):
            cx += lx
            cz += lz
            t.put(cx, y + i, cz, wood)
    t.put(x, y, z, wood)
    for d, (dx, dz) in enumerate([(1, 0), (-1, 0), (0, 1), (0, -1)]):
        if t.r.random() < .6:
            t.soft(x + dx, y, z + dz, st(log, axis='x' if dx else 'z') if '_log' in log else log)
    tops = []
    for b in range(branches):
        a = b * 2 * math.pi / branches + t.r.random()
        L_ = t.r.randint(2, 4)
        by = y + h - 2 - t.r.randrange(0, max(1, h // 3))
        px, pz = cx, cz
        for k in range(1, L_ + 1):
            nx, nz = cx + round(math.cos(a) * k), cz + round(math.sin(a) * k)
            ax = 'x' if abs(nx - px) > abs(nz - pz) else 'z'
            t.put(nx, by + k // 2, nz, st(log, axis=ax) if '_log' in log else log)
            px, pz = nx, nz
        tops.append((px, by + L_ // 2 + 1, pz))
    if dead:
        for px, py, pz in tops:
            t.soft(px, py, pz, st(log, axis='y') if '_log' in log else log)
        return
    tops.append((cx, y + h, cz))
    for px, py, pz in tops:
        rr = r * t.r.uniform(.6, .9)
        R = int(rr) + 1
        for dx in range(-R, R + 1):
            for dz in range(-R, R + 1):
                for dy in range(-1, R):
                    if dx * dx + dz * dz + (dy * 1.5) ** 2 <= rr * rr and t.r.random() < .88:
                        t.soft(px + dx, py + dy, pz + dz, leaves(leaf))


def restyle(t, box, blocks=None, bases=None):
    """Re-material a finished region: blocks maps full block names to a name or weighted mix;
    bases maps stair/slab/wall bases to new bases (block states kept)."""
    x1, y1, z1, x2, y2, z2 = box
    blocks = blocks or {}
    bases = bases or {}
    for (x, y, z), k in list(t.b.items()):
        if not (x1 <= x <= x2 and y1 <= y <= y2 and z1 <= z <= z2) or (x, y, z) in t.skirt:
            continue
        name, _, pr = k.partition('|')
        if name in blocks:
            v = blocks[name]
            if isinstance(v, list):
                v = t.r.choices([a for a, _ in v], [w for _, w in v])[0]
            t.b[(x, y, z)] = v + ('|' + pr if pr and '|' not in v else '')
            continue
        for suf in ('_stairs', '_slab', '_wall'):
            if name.endswith(suf) and name[: -len(suf)] in bases:
                nb = bases[name[: -len(suf)]]
                if A.blockstate((nb if ':' in nb else 'minecraft:' + nb) + suf):
                    t.b[(x, y, z)] = nb + suf + ('|' + pr if pr else '')
                break


def overgrow(t, box, p=.15, kind='vine', hang=0, on=None):
    """Vines (or glow lichen) on exposed faces of solid blocks; hang>0 lets vines trail down."""
    x1, y1, z1, x2, y2, z2 = box
    for (x, y, z), k in list(t.b.items()):
        if not (x1 <= x <= x2 and y1 <= y <= y2 and z1 <= z <= z2) or (x, y, z) in t.skirt or not full_cube(k):
            continue
        if on and k.split('|')[0] not in on:
            continue
        for d, (dx, dz) in DIRS.items():
            q = (x + dx, y, z + dz)
            if t.b.get(q, 'air') == 'air' and t.ok(*q) and t.r.random() < p:
                side = OPP[d]
                if kind == 'vine':
                    t.b[q] = f'vine|{side}=true'
                    for i in range(1, t.r.randint(0, hang) + 1):
                        qq = (q[0], q[1] - i, q[2])
                        if t.b.get(qq, 'air') != 'air' or not t.ok(*qq):
                            break
                        t.b[qq] = f'vine|{side}=true'
                else:
                    t.b[q] = f'{kind}|{side}=true'


def statue(t, x, y, z, facing, mat='polished_andesite', head='chiseled_stone_bricks', wing=None):
    """A small cloaked statue on a plinth (and optional wings)."""
    t.put(x, y, z, mat)
    t.put(x, y + 1, z, stairs(stair_base(mat) or 'stone_brick', OPP[facing]))
    t.put(x, y + 2, z, mat)
    t.put(x, y + 3, z, head)
    if wing:
        side = 'east' if facing in ('north', 'south') else 'south'
        sx, sz = DIRS[side]
        for k in (-1, 1):
            t.put(x + sx * k, y + 2, z + sz * k, wing)
            t.put(x + sx * k, y + 3, z + sz * k, stairs(stair_base(wing) or 'quartz', side if k > 0 else OPP[side], 'top'))


# ================================================================ OVERWORLD
def vesper_manor():
    G = 14
    t = T('vesper_manor', 48, 64, 50, G, 11)
    t.terrain('grass_block', 'dirt', 'stone', 16)
    t.trim = 'polished_blackstone_brick'
    t.jamb = 'polished_blackstone'
    t.mull = 'polished_blackstone_wall'
    for x in range(48):
        for z in range(50):
            r = t.r.random()
            if r < .22:
                t.put(x, G, z, t.r.choice(['podzol', 'coarse_dirt', 'moss_block', 'rooted_dirt']))
    V = L['vesper']
    # ---------------- crypt (Countess Maren) ----------------
    t.room(6, 1, 14, 41, 13, 45, 'deepslate_bricks', 'polished_deepslate', 'deepslate_tiles')
    t.fill(12, 2, 15, 12, 12, 44, 'deepslate_bricks')
    for z in range(16, 44, 4):
        t.air(12, 2, z, 12, 6, z + 1)
        t.put(12, 7, z, stairs('deepslate_brick', 'north', 'top'))
        t.put(12, 7, z + 1, stairs('deepslate_brick', 'south', 'top'))
        t.put(12, 8, z, 'chiseled_deepslate'); t.put(12, 8, z + 1, 'chiseled_deepslate')
    # west gallery: coffins in arched niches, ossuary shelves, candles
    for z in range(16, 44, 3):
        t.put(7, 2, z, n('coffin'))
        t.put(7, 3, z, V.lantern('east') if z % 2 else candle('red', 2, True))
        t.put(7, 2, z + 1, 'polished_deepslate')
        t.put(7, 3, z + 1, 'chiseled_deepslate')
        t.put(7, 4, z + 1, 'skeleton_skull|rotation=4' if z % 2 else candle('black', 3, True))
        t.put(8, 6, z, stairs('deepslate_brick', 'east', 'top'))
    for z in range(15, 45):
        t.put(9, 1, z, 'deepslate_tiles' if z % 2 else 'polished_blackstone_bricks')
        t.put(10, 1, z, 'red_carpet' if False else ('polished_deepslate' if z % 3 else 'chiseled_deepslate'))
    for z in range(15, 45, 6):
        t.chandelier(10, 12, z, V.lantern('north'), 3)

    def floor(x, z):
        d = math.hypot(x - 26.5, z - 29.5)
        if d < 2.5:
            return n('vesper_bricks')
        if d < 3.5:
            return 'chiseled_polished_blackstone'
        if d < 9 and int(d) % 3 == 0:
            return 'red_nether_bricks'
        if (x + z) % 7 == 0:
            return 'cracked_deepslate_tiles'
        return 'polished_deepslate' if (x + z) % 2 else 'polished_blackstone'
    cx, cz = t.arena(14, 17, 39, 41, 1, floor, 'polished_basalt', 11, cap='chiseled_deepslate', cover=4)
    # cover pillars get bases, capitals, banners and blood braziers
    for (px, pz) in t.last_pillars:
        for dx, dz in [(-1, 0), (2, 0), (0, -1), (0, 2), (1, -1), (1, 2), (-1, 1), (2, 1)]:
            f = 'east' if dx < 0 else 'west' if dx > 1 else 'south' if dz < 0 else 'north'
            t.soft(px + dx, 2, pz + dz, stairs('polished_blackstone_brick', f))
            t.soft(px + dx, 11, pz + dz, stairs('polished_blackstone_brick', f, 'top'))
        t.put(px, 6, pz - 1, V.banner('north'))
        t.put(px + 1, 6, pz + 2, V.banner('south'))
        t.put(px - 1, 7, pz + 1, V.lantern('west'))
    # vaulted ceiling ribs and bosses
    for x in range(13, 41):
        for z in range(15, 45):
            if (x - 14) % 6 == 0 or (z - 17) % 6 == 0:
                t.put(x, 12, z, 'polished_blackstone_bricks')
                t.soft(x, 11, z, 'air')
            if (x - 14) % 6 == 0 and (z - 17) % 6 == 0:
                t.put(x, 12, z, 'chiseled_polished_blackstone')
    for x in range(14, 40, 6):
        for z in range(17, 44, 6):
            if (x + z) % 12 == 7:
                t.chandelier(x + 3, 12, z + 3, prop('crimson_chandelier'), 2)
            else:
                t.chandelier(x + 3, 12, z + 3, V.lantern('north'), 1)
    # apse: dais, altar of the rite, throne before a velvet curtain flanked by braziers
    t.fill(20, 1, 40, 33, 1, 44, 'polished_blackstone_bricks')
    t.altar(26, 2, 42, 'polished_blackstone_bricks', 'polished_blackstone_brick', 'red', 'polished_blackstone_wall', 'red_carpet')
    for x in (19, 34):
        t.fill(x, 2, 40, x, 12, 40, 'polished_basalt')
        t.put(x, 2, 39, n('blood_brazier'))
    for x in range(20, 34):
        t.put(x, 11, 40, stairs('deepslate_brick', 'north', 'top'))
        t.put(x, 10, 40, 'iron_chain' if x % 3 == 0 else 'air')
    t.fill(24, 2, 44, 28, 9, 44, VELVET)
    t.fill(25, 5, 44, 27, 5, 44, 'polished_blackstone_bricks')
    t.put(26, 6, 44, prop('velvet_throne', 'north'))
    t.put(26, 9, 44, VGLASS)
    t.put(26, 10, 44, n('vesper_tracery'))
    t.chest(22, 2, 44, 'vesper_crypt', 'north')
    t.chest(30, 2, 44, 'vesper_crypt', 'north')
    for x in (16, 37):
        t.put(x, 2, 43, prop('gothic_candelabra'))
        t.put(x, 2, 18, prop('gothic_candelabra'))
    for z in range(17, 42, 5):
        t.put(40, 2, z, n('coffin'))
        t.put(40, 3, z, candle('black', 3, True))
        t.put(40, 5, z + 1, V.banner('west'))
    t.lair(26, 2, 29, 1)
    retex(t, (6, 1, 14, 41, 13, 45), 'deepslate_bricks', 'deep')
    retex(t, (6, 1, 14, 41, 13, 45), 'deepslate_tiles', [('deepslate_tiles', 6), ('cracked_deepslate_tiles', 2), ('polished_deepslate', 1)])
    overgrow(t, (6, 2, 14, 41, 12, 45), .03, 'glow_lichen')
    # ---------------- house ----------------
    y0 = G
    WALL = V.bricks
    UP = WALL
    TRIM = 'polished_blackstone_bricks'
    t.fill(8, y0, 16, 39, y0, 31, 'dark_oak_planks')
    t.walls(8, y0 + 1, 16, 39, y0 + 12, 31, WALL)
    t.air(9, y0 + 1, 17, 38, y0 + 12, 30)
    t.walls(8, y0 + 7, 16, 39, y0 + 12, 31, UP)
    for x1, x2 in ((8, 16), (31, 39)):
        t.fill(x1, y0, 9, x2, y0, 16, 'dark_oak_planks')
        t.walls(x1, y0 + 1, 9, x2, y0 + 12, 16, WALL)
        t.walls(x1, y0 + 7, 9, x2, y0 + 12, 16, UP)
        t.air(x1 + 1, y0 + 1, 10, x2 - 1, y0 + 12, 16)
    t.fill(21, y0, 8, 27, y0, 16, 'dark_oak_planks')
    t.walls(21, y0 + 1, 8, 27, y0 + 22, 16, WALL)
    t.walls(21, y0 + 7, 8, 27, y0 + 22, 16, UP)
    t.air(22, y0 + 1, 9, 26, y0 + 21, 16)
    t.air(9, y0 + 1, 16, 15, y0 + 5, 16)
    t.air(32, y0 + 1, 16, 38, y0 + 5, 16)
    t.air(22, y0 + 1, 16, 26, y0 + 5, 16)
    t.air(9, y0 + 7, 16, 15, y0 + 11, 16)
    t.air(32, y0 + 7, 16, 38, y0 + 11, 16)
    t.air(22, y0 + 7, 16, 26, y0 + 11, 16)
    RECTS = [(8, 16, 39, 31), (8, 9, 16, 16), (31, 9, 39, 16), (21, 8, 27, 16)]
    for (x1, z1, x2, z2) in RECTS:
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                if x in (x1, x2) or z in (z1, z2):
                    if t.at(x, y0 + 1, z) != 'air':
                        t.put(x, y0 + 1, z, TRIM)
                    if t.at(x, y0 + 6, z) != 'air':
                        t.put(x, y0 + 6, z, 'polished_blackstone')
                    if t.at(x, y0 + 12, z) != 'air':
                        t.put(x, y0 + 12, z, TRIM)
        for x, z in [(x1, z1), (x2, z1), (x1, z2), (x2, z2)]:
            t.fill(x, y0 + 1, z, x, y0 + 12, z, 'polished_deepslate')
    t.fill(21, y0 + 18, 8, 27, y0 + 18, 8, TRIM)
    t.fill(21, y0 + 22, 8, 27, y0 + 22, 16, TRIM)
    for x, z in [(21, 8), (27, 8)]:
        t.fill(x, y0 + 1, z, x, y0 + 22, z, 'polished_deepslate')
    # weathered masonry: signature brick below, slate tiles and dark brick above
    VMIX = [(WALL, 70), ('nether_bricks', 6), ('cracked_nether_bricks', 3), ('mud_bricks', 1), ('cracked_deepslate_bricks', 3)]
    retex(t, (0, y0 + 1, 0, 47, y0 + 24, 49), (WALL, UP), VMIX, moss=[('cobbled_deepslate', 3), ('mossy_cobblestone', 1)], ground=y0 + 1)
    for (x1, z1, x2, z2) in RECTS:     # polychrome bands
        band(t, x1, z1, x2, z2, y0 + 4, 'deepslate_tiles')
        band(t, x1, z1, x2, z2, y0 + 10, 'deepslate_tiles')
    band(t, 21, 8, 27, 16, y0 + 15, 'deepslate_tiles')
    band(t, 21, 8, 27, 16, y0 + 20, 'deepslate_tiles')
    t.fill(9, y0 + 6, 17, 27, y0 + 6, 30, 'dark_oak_planks')
    t.fill(9, y0 + 6, 10, 15, y0 + 6, 16, 'dark_oak_planks')
    t.fill(32, y0 + 6, 10, 38, y0 + 6, 16, 'dark_oak_planks')
    t.fill(22, y0 + 6, 9, 26, y0 + 6, 16, 'dark_oak_planks')
    t.fill(22, y0 + 12, 9, 26, y0 + 12, 15, 'dark_oak_planks')
    # ---- facades: plinth, string course, cornice and pilasters around every block
    for (x1, z1, x2, z2) in RECTS:
        ring_trim(t, x1, z1, x2, z2, y0 + 1, 'polished_blackstone_brick', 'bottom')
    # windows: north facade (z=9 on wings, z=16 main), side walls, rear
    P = VPANE
    for x1, x2 in ((8, 16), (31, 39)):
        t.lancet('x', 9, (x1 + x2) // 2, y0 + 2, 3, P, 3, TRACERY, -1)
        t.lancet('x', 9, (x1 + x2) // 2, y0 + 8, 3, P, 3, TRACERY, -1)
    for xx in (18, 30):
        t.lancet('x', 16, xx, y0 + 2, 3, P, 1, TRACERY, -1)
        t.lancet('x', 16, xx, y0 + 8, 3, P, 1, TRACERY, -1)
    for z in (19, 23, 27):
        t.lancet('z', 8, z, y0 + 2, 3, P, 1, TRACERY, -1)
        t.lancet('z', 8, z, y0 + 8, 3, P, 1, TRACERY, -1)
        t.lancet('z', 39, z, y0 + 2, 9, P, 1, TRACERY, 1)
    for z in (12, 14):
        t.lancet('z', 8, z, y0 + 2, 3, P, 1, TRACERY, -1)
        t.lancet('z', 39, z, y0 + 2, 3, P, 1, TRACERY, 1)
        t.lancet('z', 8, z, y0 + 8, 3, P, 1, TRACERY, -1)
    for x in (11, 15, 19):
        t.lancet('x', 31, x, y0 + 2, 3, P, 1, TRACERY, 1)
        t.lancet('x', 31, x, y0 + 8, 3, P, 1, TRACERY, 1)
    for x in (30, 34, 37):
        t.lancet('x', 31, x, y0 + 2, 9, P, 1, TRACERY, 1)
    t.air(23, y0 + 1, 8, 25, y0 + 4, 8)
    t.door2(23, y0 + 1, 8, 'dark_oak', 'north', 'left')
    t.door2(25, y0 + 1, 8, 'dark_oak', 'north', 'right')
    t.put(24, y0 + 1, 8, 'air'); t.put(24, y0 + 2, 8, 'air'); t.put(24, y0 + 3, 8, 'air')
    t.put(24, y0 + 4, 8, TRACERY)
    t.put(23, y0 + 4, 8, stairs('polished_blackstone_brick', 'east', 'top'))
    t.put(25, y0 + 4, 8, stairs('polished_blackstone_brick', 'west', 'top'))
    t.lancet('x', 8, 24, y0 + 8, 4, P, 3, TRACERY, -1)
    t.rose('x', 8, 24, y0 + 15, 2.4, TRACERY, lambda d, th: VGLASS, 'redstone_lamp|lit=true')
    for z in (11, 13):
        t.lancet('z', 21, z, y0 + 14, 5, P, 1, TRACERY, -1)
        t.lancet('z', 27, z, y0 + 14, 5, P, 1, TRACERY, 1)
    for (x1, z1, x2, z2) in RECTS:
        ring_trim(t, x1, z1, x2, z2, y0 + 6, 'polished_blackstone_brick', 'top')
        pilasters(t, x1, z1, x2, z2, y0 + 2, y0 + 10, 4, 'polished_deepslate', 'polished_deepslate')
    ring_trim(t, 21, 8, 27, 16, y0 + 18, 'polished_blackstone_brick', 'top')
    # porch: clustered columns, pointed arches, balcony over it
    t.fill(19, y0, 2, 29, y0, 7, 'polished_blackstone_bricks')
    for x in range(20, 29):
        t.put(x, y0, 1, stairs('polished_blackstone_brick', 'south'))
    for x, z in [(20, 3), (28, 3), (20, 7), (28, 7)]:
        t.pillar(x, z, y0 + 1, y0 + 4, 'polished_blackstone_wall', 'polished_blackstone_bricks', 'chiseled_polished_blackstone')
    for x in range(21, 28):
        t.put(x, y0 + 4, 3, stairs('polished_blackstone_brick', 'west' if x < 24 else 'east', 'top') if x in (21, 27) else 'polished_blackstone_bricks' if x != 24 else TRACERY)
    for z in range(4, 7):
        for x in (20, 28):
            t.put(x, y0 + 4, z, stairs('polished_blackstone_brick', 'north' if z == 4 else 'south', 'top') if z != 5 else 'polished_blackstone_bricks')
    t.fill(19, y0 + 5, 2, 29, y0 + 5, 7, 'polished_blackstone_bricks')
    ring_trim(t, 19, 2, 29, 7, y0 + 5, 'polished_blackstone_brick', 'top', need_wall=False)
    for x in range(19, 30):
        t.put(x, y0 + 6, 2, 'polished_blackstone_wall' if x % 2 else n('vesper_tracery'))
    for z in range(3, 8):
        t.put(19, y0 + 6, z, 'polished_blackstone_wall'); t.put(29, y0 + 6, z, 'polished_blackstone_wall')
    for x, z in [(19, 2), (29, 2)]:
        t.put(x, y0 + 7, z, V.lantern('north'))
    t.air(23, y0 + 7, 8, 25, y0 + 9, 8)
    t.door2(24, y0 + 7, 8, 'dark_oak', 'north')
    t.air(23, y0 + 7, 8, 23, y0 + 9, 8); t.air(25, y0 + 7, 8, 25, y0 + 9, 8)
    t.put(23, y0 + 7, 8, P); t.put(25, y0 + 7, 8, P); t.put(23, y0 + 8, 8, P); t.put(25, y0 + 8, 8, P)
    t.fill(23, y0 + 1, 3, 25, y0 + 1, 7, 'red_carpet')
    t.put(21, y0 + 1, 4, V.lantern('south'))
    t.put(27, y0 + 1, 4, V.lantern('south'))
    t.put(22, y0 + 6, 5, prop('velvet_chair', 'north')); t.put(26, y0 + 6, 5, prop('velvet_chair', 'north'))
    t.put(24, y0 + 6, 6, 'potted_wither_rose')
    # ---- roofs: mixed slate, eave brackets, iron cresting, finials, dormers
    R = 'deepslate_tile'
    RM = MIX['roof_deep']
    t.gable(8, 16, 39, 31, y0 + 13, 'x', R, 'deepslate_tiles', 1, 1, UP, None, 'iron_bars', finial=['polished_blackstone_wall', 'lightning_rod'], mix=RM)
    for x1, x2 in ((8, 16), (31, 39)):
        t.gable(x1, 9, x2, 16, y0 + 13, 'z', R, 'deepslate_tiles', 2, 1, UP, P, 'iron_bars', finial=['polished_blackstone_wall', 'lightning_rod'], mix=RM)
    for (x1, z1, x2, z2) in RECTS[:3]:
        ring_trim(t, x1, z1, x2, z2, y0 + 12, 'polished_blackstone_brick', 'top')
    for x in (12, 18, 30, 36):
        dormer(t, 'x', 'south', x, 31, y0 + 14, R, 'deepslate_bricks', P, 3, 'polished_blackstone_wall')
    for x in (19, 29):
        dormer(t, 'x', 'north', x, 16, y0 + 14, R, 'deepslate_bricks', P, 2, 'polished_blackstone_wall')
    t.hip(21, 8, 27, 16, y0 + 23, R, 'deepslate_tiles', 2, 1)
    corbel_ring(t, 21, 8, 27, 16, y0 + 21, 'polished_blackstone_brick')
    for x, z in [(20, 7), (28, 7), (20, 17), (28, 17)]:
        t.put(x, y0 + 22, z, 'polished_blackstone_bricks')
        pinnacle(t, x, y0 + 23, z, 'polished_blackstone_wall', [V.lantern('north')], 2)
    t.fill(24, y0 + 31, 12, 24, y0 + 34, 12, 'iron_bars')
    t.put(24, y0 + 35, 12, 'lightning_rod')
    for x, z, f in [(20, 8, 'north'), (28, 8, 'north'), (20, 16, 'south'), (28, 16, 'south')]:
        gargoyle(t, x, y0 + 18, z, f)
    for x, z, f in [(7, 16, 'west'), (40, 16, 'east'), (7, 31, 'west'), (40, 31, 'east'), (7, 9, 'north'), (40, 9, 'north')]:
        t.soft(x, y0 + 12, z, prop('bat_gargoyle', f))
    # round turret at the east wing corner: corbelled gallery and slate spire
    t.cyl(40, y0, 9, y0 + 17, 3.2, 'deepslate_bricks', 1.2)
    t.disk(40, y0, 9, 2.2, 'dark_oak_planks')
    for y in range(y0 + 1, y0 + 17):
        t.disk(40, y, 9, 2.0, 'air')
    t.disk(40, y0 + 6, 9, 2.2, 'dark_oak_planks')
    t.disk(40, y0 + 12, 9, 2.2, 'dark_oak_planks')
    for y in (y0 + 1, y0 + 6, y0 + 12):
        t.ring(40, y, 9, 3.2, TRIM, 1.2)
    for y in (y0 + 3, y0 + 9, y0 + 14):
        for dx, dz in [(3, 0), (0, -3), (2, 2), (-2, -2)]:
            t.put(40 + dx, y, 9 + dz, VGLASS)
            t.put(40 + dx, y + 1, 9 + dz, VGLASS)
    for i, (x, z) in enumerate(t.ring_cells(40, 9, 4.0)):
        dx, dz = x - 40, z - 9
        f = ('west' if dx > 0 else 'east') if abs(dx) >= abs(dz) else ('north' if dz > 0 else 'south')
        t.soft(x, y0 + 17, z, stairs('polished_blackstone_brick', f, 'top'))
        t.put(x, y0 + 18, z, 'polished_blackstone_bricks')
        t.put(x, y0 + 19, z, 'polished_blackstone_wall' if i % 2 else 'air')
    t.cone(40, y0 + 19, 9, 3.4, 13, 'deepslate_tiles', ['iron_bars', 'lightning_rod'])
    retex_shapes(t, (36, y0 + 19, 5, 44, y0 + 33, 13), 'deepslate_tile', [('deepslate_tile', 6), ('deepslate_brick', 2), ('cobbled_deepslate', 1)])
    for x in (12, 35):
        chimney(t, x, 23, y0 + 12, y0 + 25, 'bricks', 'polished_blackstone_brick_slab|type=bottom')
    retex(t, (10, y0 + 12, 21, 38, y0 + 26, 26), 'bricks', 'brick')
    # ---------------- interiors ----------------
    # hall and grand staircase (x21..27)
    t.fill(22, y0, 9, 26, y0, 30, 'polished_blackstone')
    for z in range(9, 31):
        t.put(24, y0, z, 'red_nether_bricks' if z % 3 == 0 else 'crimson_planks')
        t.put(23, y0, z, 'polished_blackstone_bricks'); t.put(25, y0, z, 'polished_blackstone_bricks')
    t.stair_run(21, y0 + 1, 19, 0, 1, 5, 'dark_oak', 2)
    t.air(21, y0 + 6, 18, 22, y0 + 6, 24)
    for z in range(18, 26):
        t.put(23, y0 + 7, z, 'dark_oak_fence')
    for x in (20, 28):
        for z in range(17, 31):
            if z % 3 == 1:
                t.pillar(x, z, y0 + 1, y0 + 5, 'stripped_dark_oak_log', 'polished_blackstone_bricks', 'chiseled_polished_blackstone')
    t.chandelier(24, y0 + 11, 12, prop('crimson_chandelier'), 2)
    t.chandelier(24, y0 + 5, 22, prop('crimson_chandelier'), 0)
    t.put(22, y0 + 1, 10, prop('gothic_candelabra', 'east'))
    t.put(26, y0 + 1, 10, prop('gothic_candelabra', 'west'))
    t.put(22, y0 + 1, 14, prop('velvet_chair', 'east'))
    t.put(26, y0 + 1, 14, prop('velvet_chair', 'west'))
    t.put(24, y0 + 7, 9, prop('vanity_mirror', 'south'))
    for z in (10, 13):
        t.put(22, y0 + 3, z, V.banner('east')); t.put(26, y0 + 3, z, V.banner('west'))
    t.put(22, y0 + 1, 12, 'potted_crimson_roots'); t.put(26, y0 + 1, 12, 'potted_crimson_roots')
    # dining room with the crypt stair
    for x in range(9, 20):
        for z in range(17, 31):
            t.put(x, y0, z, 'dark_oak_planks' if (x + z) % 4 else 'stripped_dark_oak_wood')
    rug(t, 12, 21, 18, 26, y0 + 1, 'red', 'black')
    for x in range(13, 18):
        for z in (23, 24):
            t.put(x, y0 + 1, z, prop('dining_table'))
        t.put(x, y0 + 1, 22, prop('velvet_chair', 'south'))
        t.put(x, y0 + 1, 25, prop('velvet_chair', 'north'))
    t.put(12, y0 + 1, 23, prop('velvet_throne', 'east'))
    t.put(18, y0 + 1, 24, prop('velvet_chair', 'west'))
    t.chandelier(15, y0 + 5, 23, prop('crimson_chandelier'), 0)
    for x in range(13, 20):
        t.put(x, y0 + 1, 30, prop('wine_rack'))
        t.put(x, y0 + 2, 30, prop('wine_rack'))
        t.put(x, y0 + 3, 30, 'dark_oak_slab|type=bottom')
    t.put(19, y0 + 4, 30, V.banner('north'))
    t.stair_run(9, y0, 18, 0, 1, 13, 'deepslate_brick', 2, None, True)
    for z in range(17, 22):
        t.put(11, y0 + 1, z, 'dark_oak_fence')
    t.put(11, y0 + 1, 17, 'dark_oak_fence')
    t.air(9, 2, 31, 11, 5, 31)
    t.air(9, 2, 30, 10, 5, 30)
    fireplace(t, 'z', 8, 28, y0 + 1, 'east', top=y0 + 11)
    t.put(9, y0 + 1, 26, n('fur_rug') + '|facing=north' if False else 'black_carpet')
    # ballroom (x29..38), double height, minstrel gallery
    for x in range(29, 39):
        for z in range(17, 31):
            t.put(x, y0, z, 'polished_blackstone' if (x // 2 + z // 2) % 2 else 'polished_deepslate')
            t.air(x, y0 + 6, z, x, y0 + 6, z)
    for z in range(18, 30):
        t.put(33, y0, z, 'red_wool')
        t.put(34, y0, z, 'red_wool')
    t.fill(36, y0 + 1, 21, 38, y0 + 1, 26, 'polished_blackstone_bricks')
    t.put(37, y0 + 2, 23, prop('velvet_throne', 'west'))
    t.put(37, y0 + 2, 24, prop('velvet_throne', 'west'))
    t.fill(38, y0 + 2, 22, 38, y0 + 8, 25, VELVET)
    for x, z in [(31, 20), (35, 20), (31, 27), (35, 27)]:
        t.chandelier(x, y0 + 11, z, prop('crimson_chandelier'), 2)
    for z in (18, 29):
        for x in range(30, 37, 3):
            t.put(x, y0 + 1, z, prop('gothic_candelabra', 'south' if z == 18 else 'north'))
    t.post(33, y0 + 1, 24, 'vesper')
    for x in range(30, 38, 3):
        t.put(x, y0 + 7, 30, V.banner('north'))
        t.put(x, y0 + 7, 17, V.banner('south'))
    for z in range(17, 31):
        t.put(29, y0 + 6, z, 'dark_oak_planks')
        t.put(30, y0 + 6, z, stairs('dark_oak', 'west', 'top'))
        t.put(30, y0 + 7, z, 'dark_oak_fence')
    t.put(29, y0 + 7, 20, 'note_block'); t.put(29, y0 + 7, 26, 'jukebox')
    # 2nd floor: bedrooms over the dining room
    t.fill(9, y0 + 7, 24, 20, y0 + 11, 24, 'dark_oak_planks')
    t.air(18, y0 + 7, 24, 19, y0 + 8, 24)
    t.door2(18, y0 + 7, 24, 'dark_oak', 'north')
    rug(t, 11, 26, 16, 29, y0 + 7, 'red', 'black')
    bed(t, 10, y0 + 7, 27, 'west', 'red') if False else bed(t, 11, y0 + 7, 28, 'west', 'red')
    t.put(12, y0 + 7, 30, prop('vanity_mirror', 'north'))
    t.chest(14, y0 + 7, 30, 'vesper_manor', 'north')
    t.put(9, y0 + 7, 30, 'potted_wither_rose')
    t.put(17, y0 + 7, 30, prop('gothic_candelabra', 'north'))
    bed(t, 11, y0 + 7, 19, 'west', 'black')
    t.put(16, y0 + 7, 18, prop('gothic_candelabra', 'south'))
    t.put(9, y0 + 7, 21, n('coffin'))
    shelves(t, 'x', 17, 12, 16, y0 + 7, 2, 'south')
    t.put(14, y0 + 7, 21, prop('velvet_chair', 'north'))
    # west wing: library on both floors
    shelves(t, 'x', 10, 9, 15, y0 + 7, 4, 'south')
    for z in range(11, 16):
        t.put(9, y0 + 7, z, 'bookshelf'); t.put(9, y0 + 8, z, 'chiseled_bookshelf|facing=east')
    t.put(12, y0 + 7, 13, 'lectern|facing=north')
    t.put(13, y0 + 7, 13, prop('velvet_chair', 'west'))
    t.put(11, y0 + 7, 15, n('hemomancy_table'))
    t.chandelier(12, y0 + 11, 13, prop('crimson_chandelier'), 1)
    shelves(t, 'x', 10, 9, 15, y0 + 1, 3, 'south', candles=False)
    t.put(12, y0 + 1, 13, prop('dining_table'))
    t.put(11, y0 + 1, 13, prop('velvet_chair', 'east'))
    t.put(13, y0 + 1, 13, prop('velvet_chair', 'west'))
    t.put(12, y0 + 1, 15, n('blood_press'))
    rug(t, 10, 12, 14, 14, y0 + 1, 'black', 'red') if False else None
    # east wing: parlour below, master bedroom above
    rug(t, 33, 11, 37, 14, y0 + 1, 'red', 'black')
    t.put(33, y0 + 1, 11, prop('velvet_chair', 'south'))
    t.put(36, y0 + 1, 11, prop('velvet_chair', 'south'))
    t.put(34, y0 + 1, 12, prop('dining_table')); t.put(35, y0 + 1, 12, prop('dining_table'))
    t.put(35, y0 + 1, 15, prop('wine_rack'))
    t.put(38, y0 + 1, 13, 'jukebox')
    t.put(32, y0 + 1, 10, 'potted_crimson_fungus')
    bed(t, 33, y0 + 7, 13, 'north', 'black')
    t.put(32, y0 + 7, 11, prop('gothic_candelabra', 'east')); t.put(34, y0 + 7, 11, prop('gothic_candelabra', 'west'))
    t.put(37, y0 + 7, 15, prop('vanity_mirror', 'west'))
    t.put(37, y0 + 7, 10, n('coffin'))
    rug(t, 32, 14, 36, 15, y0 + 7, 'red')
    t.stair_run(38, y0 + 1, 21, 0, -1, 5, 'dark_oak', 1)
    t.air(38, y0 + 6, 16, 38, y0 + 6, 20)
    # tower: study at the top
    t.put(24, y0 + 13, 12, 'lectern|facing=south')
    shelves(t, 'x', 9, 22, 26, y0 + 13, 2, 'south')
    t.put(22, y0 + 13, 15, n('runeforge')) if False else t.put(22, y0 + 13, 15, 'cartography_table')
    t.chandelier(24, y0 + 21, 12, V.lantern('north'), 2)
    # ---------------- grounds ----------------
    # wrought-iron fence on stone posts with lamps
    for x in range(48):
        for z in (1, 48):
            t.put(x, G + 1, z, 'iron_bars' if x % 4 else 'polished_blackstone_bricks')
            if x % 4 == 0:
                t.put(x, G + 2, z, n('vesper_lamp') if x % 8 == 0 else 'polished_blackstone_wall')
            else:
                t.put(x, G + 2, z, 'iron_bars' if x % 2 else 'air')
    for z in range(1, 49):
        for x in (1, 46):
            t.put(x, G + 1, z, 'iron_bars' if z % 4 else 'polished_blackstone_bricks')
            if z % 4 == 0:
                t.put(x, G + 2, z, n('vesper_lamp') if z % 8 == 0 else 'polished_blackstone_wall')
            else:
                t.put(x, G + 2, z, 'iron_bars' if z % 2 else 'air')
    t.air(22, G + 1, 1, 26, G + 3, 1)
    for x in (21, 27):
        t.fill(x, G + 1, 1, x, G + 4, 1, 'polished_blackstone_bricks')
        t.put(x, G + 5, 1, prop('bat_gargoyle', 'north'))
    for x in range(22, 27):
        t.put(x, G + 4, 1, 'iron_bars')
    t.put(24, G + 5, 1, 'polished_blackstone_wall'); t.put(24, G + 6, 1, V.lantern('north'))
    path(t, [(24, 0), (24, 2)], G, 2, [(n('night_road'), 5), ('polished_blackstone_bricks', 2)])
    path(t, [(24, 2), (24, 8)], G, 1, [(n('night_road'), 5), ('polished_blackstone_bricks', 2), ('cracked_polished_blackstone_bricks', 1)])
    # parterre: clipped hedges around bloodrose beds, a blood fountain in the middle of each
    for x1, x2 in ((4, 17), (31, 44)):
        hedge(t, x1, 3, x2, 3, G + 1, 'spruce')
        hedge(t, x1, 8, x2, 8, G + 1, 'spruce')
        hedge(t, x1, 3, x1, 8, G + 1, 'spruce')
        hedge(t, x2, 3, x2, 8, G + 1, 'spruce')
        for x in range(x1 + 1, x2):
            for z in range(4, 8):
                t.put(x, G, z, n('dusk_sod') if z in (4, 7) else 'gravel')
                if z in (4, 7):
                    t.put(x, G + 1, z, n('bloodrose') + '|age=3' if (x + z) % 2 else 'rose_bush|half=lower')
                    if (x + z) % 2 == 0:
                        t.put(x, G + 2, z, 'rose_bush|half=upper')
        fx = (x1 + x2) // 2
        t.fill(fx - 1, G, 5, fx + 1, G, 6, 'polished_blackstone_bricks')
        t.put(fx, G + 1, 5, n('blood_basin') + '|blood=4,powered=false')
        t.put(fx, G + 1, 6, n('blood_basin') + '|blood=3,powered=false')
        t.put(fx - 1, G + 1, 5, 'polished_blackstone_wall'); t.put(fx + 1, G + 1, 6, 'polished_blackstone_wall')
        t.put(fx - 1, G + 2, 5, V.lantern('north')); t.put(fx + 1, G + 2, 6, V.lantern('north'))
    for x in (5, 18, 30, 43):
        lamp_post(t, x, G + 1, 10)
    # side gardens: gravel walks, hedges, statues of bats
    path(t, [(4, 12), (4, 30)], G, 0, [('gravel', 5), ('cobblestone', 1), ('mossy_cobblestone', 1)])
    path(t, [(44, 14), (44, 30)], G, 0, [('gravel', 5), ('cobblestone', 1), ('mossy_cobblestone', 1)])
    for z in (14, 20, 26):
        t.put(5, G + 1, z, 'polished_blackstone_bricks'); t.put(5, G + 2, z, prop('bat_gargoyle', 'west'))
        t.put(43, G + 1, z, 'polished_blackstone_bricks'); t.put(43, G + 2, z, prop('bat_gargoyle', 'east'))
    # cemetery behind the manor, with a chapel mausoleum
    path(t, [(24, 32), (24, 47)], G, 1, [('gravel', 6), ('cobblestone', 2), ('mossy_cobblestone', 2), ('coarse_dirt', 1)])
    stones = ['polished_blackstone', 'stone_brick', 'mossy_stone_brick', 'cobbled_deepslate', 'deepslate_brick']
    for x in range(5, 44, 3):
        for z in (35, 39, 43):
            if 19 <= x <= 29:
                continue
            tomb(t, x + (z % 2), G, z, 'south', None, t.r.choice(stones), (x + z) % 5 == 0, t.r.choice(['wither_rose', 'lily_of_the_valley', 'poppy', n('bloodrose') + '|age=3']))
    t.fill(20, G, 36, 28, G, 44, 'polished_blackstone_bricks')
    t.walls(21, G + 1, 37, 27, G + 6, 43, 'deepslate_bricks')
    retex(t, (21, G + 1, 37, 27, G + 6, 43), 'deepslate_bricks', 'deep', moss='mossy', ground=G + 1)
    t.air(22, G + 1, 38, 26, G + 6, 42)
    t.air(24, G + 1, 37, 24, G + 3, 37)
    t.put(23, G + 3, 37, stairs('deepslate_brick', 'east', 'top')); t.put(25, G + 3, 37, stairs('deepslate_brick', 'west', 'top'))
    t.put(24, G + 4, 37, 'chiseled_deepslate')
    t.put(24, G + 5, 37, V.pane)
    for x in (21, 27):
        for z in (37, 43):
            pinnacle(t, x, G + 7, z, 'deepslate_brick_wall', 'lightning_rod', 1)
    t.lancet('z', 21, 40, G + 2, 3, V.pane, 1, 'chiseled_deepslate')
    t.lancet('z', 27, 40, G + 2, 3, V.pane, 1, 'chiseled_deepslate')
    t.gable(21, 37, 27, 43, G + 7, 'z', 'deepslate_tile', 'deepslate_tiles', 1, 1, 'deepslate_bricks', V.pane, 'iron_bars', mix=RM)
    t.put(24, G + 1, 41, n('coffin'))
    t.put(24, G + 1, 40, candle('red', 3, True))
    t.put(22, G + 1, 42, prop('gothic_candelabra', 'south')); t.put(26, G + 1, 42, prop('gothic_candelabra', 'south'))
    t.put(24, G + 3, 42, V.banner('north'))
    for x, z in [(22, 37), (26, 37)]:
        t.put(x, G + 1, z - 1, 'polished_blackstone_wall'); t.put(x, G + 2, z - 1, V.lantern('north'))
    # old trees, dead trees, shrubs and undergrowth
    for x, z, dead in [(4, 33, False), (43, 34, True), (6, 46, True), (42, 46, False), (3, 21, False), (45, 24, True), (15, 46, False), (34, 45, True)]:
        tree2(t, x, G + 1, z, 7 + (x % 3), 'dark_oak_log', 'dark_oak', 3.2, dead)
    for x, z in [(7, 12), (41, 20), (9, 33), (38, 33), (18, 33), (30, 34)]:
        bush(t, x, G + 1, z, t.r.choice(['dark_oak', 'azalea', 'spruce']), 1.3)
    scatter(t, 2, 2, 45, 47, G, ['short_grass', 'short_grass', 'fern', 'wither_rose', 'lily_of_the_valley', 'brown_mushroom', 'large_fern|upper', 'dead_bush'], .08,
            on=('grass_block', 'podzol', 'moss_block', 'coarse_dirt'))
    import manor_wings as MW          # servants' wing, conservatory, wine cellar (round 8)
    MW.build(t, globals())
    return t


REG = {}


def reg(fn, dim, biomes, terrain='none', spacing=40, sep=16, salt=0, step='surface_structures', height=None, heightmap='WORLD_SURFACE_WG', cuts=()):
    REG[fn.__name__] = dict(fn=fn, dim=dim, biomes=biomes, terrain=terrain, spacing=spacing, sep=sep, salt=salt, step=step,
                            height=height, heightmap=heightmap, cuts=cuts)


reg(vesper_manor, 'overworld', ['minecraft:dark_forest', 'minecraft:pale_garden'], 'none', 44, 18, 30310001, cuts=(8, 16, 22, 28))


def ruin(t, x1, y1, z1, x2, y2, z2, p=.35, keep=None):
    """Knock random holes into the top of a region to make it read as a ruin."""
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            h = y2 - int(t.r.random() ** 2 * (y2 - y1) * p * 2)
            for y in range(h + 1, y2 + 1):
                k = t.at(x, y, z)
                if k and k != 'air' and (keep is None or not keep(x, y, z)):
                    t.put(x, y, z, 'air')


def skulls(t, x, y, z, facing):
    t.put(x, y, z, st('skeleton_wall_skull', facing=facing))


def strigoi_crypt():
    S = L['strigoi']
    G = 14
    t = T('strigoi_crypt', 41, 40, 41, G, 21)
    t.terrain('grass_block', 'mud', 'stone', 14)
    for x in range(41):
        for z in range(41):
            r = t.r.random()
            t.put(x, G, z, 'mud' if r < .3 else 'moss_block' if r < .45 else 'grass_block')
            if r > .9:
                t.put(x, G + 1, z, 'short_grass')
    # stagnant pools
    for cx, cz, r in [(5, 6, 3.5), (35, 33, 4), (34, 6, 2.5)]:
        t.disk(cx, G, cz, r, 'water')
        t.disk(cx, G - 1, cz, r, 'mud')
        t.disk(cx, G + 1, cz, r - 1, 'lily_pad')
    # ---------------- catacomb ring and ossuary arena ----------------
    t.room(1, 0, 1, 39, 10, 39, S.bricks, 'mossy_cobblestone', 'deepslate_bricks')
    # arena (The Gorged One) x10..30
    t.walls(10, 1, 10, 30, 9, 30, S.bricks)
    def fl(x, z):
        d = math.hypot(x - 20, z - 20)
        if d < 2.5:
            return n('blood_basin') + '|blood=4,powered=false'
        return 'mud_bricks' if d < 4 else 'mossy_stone_bricks' if (x * 7 + z * 3) % 5 == 0 else S.bricks
    t.arena(11, 11, 29, 29, 0, fl, 'bone_block', 9, cover=3, cap='chiseled_stone_bricks')
    t.ring(20, 1, 20, 4, slab(S.brick), 1)
    for x in range(11, 30):
        for z in range(11, 30):
            if (x - 11) % 6 == 0 and (z - 11) % 6 == 0:
                t.chandelier(x, 9, z, S.lantern('north'), 2)
    # doorways from the ring into the arena on all four sides
    for a in (19, 20, 21):
        t.air(a, 1, 10, a, 4, 10); t.air(a, 1, 30, a, 4, 30)
        t.air(10, 1, a, 10, 4, a); t.air(30, 1, a, 30, 4, a)
    for u in (18, 22):
        for v in (10, 30):
            t.put(u, 5, v, 'chiseled_stone_bricks'); t.put(v, 5, u, 'chiseled_stone_bricks')
    # ossuary walls: bone niches with skulls in the outer wall, cobwebs, spawners
    for u in range(3, 38, 2):
        for (x, z, f) in [(u, 1, 'south'), (u, 39, 'north'), (1, u, 'east'), (39, u, 'west')]:
            for y in (2, 4, 6):
                t.put(x, y, z, 'bone_block|axis=y' if (u + y) % 4 else 'bone_block|axis=x')
            dx, dz = DIRS[f]
            if u % 4 == 1:
                skulls(t, x + dx, 3, z + dz, f)
            if u % 6 == 3:
                t.put(x + dx, 5, z + dz, S.lantern(f))
    for i in range(70):
        x, z = t.r.randrange(2, 39), t.r.randrange(2, 39)
        if not (10 <= x <= 30 and 10 <= z <= 30):
            t.put(x, t.r.choice([8, 9]), z, 'cobweb')
            if t.r.random() < .3:
                t.put(x, 1, z, t.r.choice(['bone_block', 'skeleton_skull|rotation=' + str(t.r.randrange(16)), 'cobweb']))
    for x, z in [(5, 5), (35, 35), (35, 5)]:
        t.spawner(x, 1, z, 'zombie')
        t.walls(x - 1, 1, z - 1, x + 1, 2, z + 1, 'iron_bars')
        t.put(x, 2, z, 'air')
    t.chest(3, 1, 36, 'strigoi_crypt', 'east')
    t.chest(37, 1, 21, 'strigoi_crypt', 'west')
    t.chest(20, 1, 28, 'strigoi_crypt', 'north')
    for x, z in [(5, 20), (35, 20), (20, 5), (20, 35)]:
        t.put(x, 1, z, n('coffin'))
        t.put(x, 2, z, candle('green', 3, True))
    t.lair(20, 1, 15, 4)
    # ---------------- sunken mausoleum ----------------
    F = 11
    t.room(12, F, 12, 28, F + 10, 28, S.bricks, 'mossy_stone_bricks', False)
    t.air(13, F + 1, 13, 27, F + 14, 27)
    for x, z in [(12, 12), (28, 12), (12, 28), (28, 28)]:
        t.fill(x, F, z, x, F + 13, z, 'mossy_stone_bricks')
        t.put(x, F + 14, z, 'mossy_stone_brick_wall')
        t.put(x, F + 15, z, S.lantern('north'))
    for x in range(12, 29):
        for z in (12, 28):
            t.put(x, F + 1, z, 'mossy_stone_bricks'); t.put(x, F + 10, z, 'chiseled_stone_bricks')
    for z in range(12, 29):
        for x in (12, 28):
            t.put(x, F + 1, z, 'mossy_stone_bricks'); t.put(x, F + 10, z, 'chiseled_stone_bricks')
    for c in (16, 20, 24):
        for ax, fx, o in [('x', 12, -1), ('x', 28, 1), ('z', 12, -1), ('z', 28, 1)]:
            if not (ax == 'x' and fx == 12 and c == 20):
                t.lancet(ax, fx, c, F + 4, 4, S.pane, 1, 'chiseled_stone_bricks', 0)
    # broken dome
    t.dome(20, F + 10, 20, 8, S.bricks, 7, rib='mossy_stone_bricks')
    ruin(t, 12, F + 12, 12, 28, F + 18, 28, .22)
    # floor oculus over the arena
    t.disk(20, F, 20, 3.2, 'air')
    t.ring(20, F + 1, 20, 3.6, 'iron_bars', .8)
    t.disk(20, F - 1, 20, 3.2, 'air')
    # north entrance trench from ground level
    t.air(18, F + 1, 4, 22, G + 6, 11)
    t.fill(18, F, 4, 22, F, 12, 'mossy_stone_bricks')
    t.stair_run(18, G, 4, 0, 1, 3, 'mossy_stone_brick', 5, None, True)
    for z in range(4, 12):
        for x in (17, 23):
            t.fill(x, F, z, x, G + 1, z, S.bricks)
            if z % 3 == 0:
                t.put(x, G + 2, z, S.lantern('north'))
    t.air(19, F + 1, 12, 21, F + 4, 12)
    t.put(20, F + 5, 12, 'chiseled_stone_bricks')
    for x in (18, 22):
        t.put(x, F + 6, 11, n('bat_gargoyle') + '|facing=north')
    # interior: sarcophagi, candles, cobwebs; stair down along the west
    for z in (15, 25):
        for x in (15, 25):
            t.fill(x - 1, F + 1, z, x + 1, F + 1, z, 'polished_deepslate')
            t.fill(x - 1, F + 2, z, x + 1, F + 2, z, slab('mossy_stone_brick'))
            t.put(x, F + 3, z, candle('green', 2, True))
    t.altar(20, F, 25, 'mossy_stone_bricks', 'mossy_stone_brick', 'green', 'mossy_stone_brick_wall')
    t.disk(20, F, 20, 3.2, 'air')
    for z in (14, 26):
        t.put(13, F + 4, z, S.banner('east')); t.put(27, F + 4, z, S.banner('west'))
    # west passage and long stair down to the ring
    t.air(12, F + 1, 15, 12, F + 3, 16)
    t.room(4, F - 1, 13, 12, F + 4, 18, S.bricks, 'mossy_stone_bricks')
    t.air(12, F + 1, 15, 12, F + 3, 16)
    t.stair_run(6, F, 14, 0, 1, 11, 'mossy_stone_brick', 2, None, True)
    t.air(6, 1, 25, 7, 3, 26)
    t.fill(5, F - 1, 13, 8, F - 1, 18, 'air')
    for z in range(13, 26):
        t.put(5, F - 12 + (z - 13), z, None)
    ruin(t, 4, F + 2, 13, 12, F + 4, 18, .6)
    # graveyard and dead trees around
    for x, z in [(4, 26), (7, 29), (4, 33), (31, 14), (35, 18), (32, 24), (11, 35), (15, 36), (27, 35), (30, 31)]:
        grave(t, x, G, z, 'north', 'mossy_cobblestone_wall', (x + z) % 3 == 0)
    for x, z in [(3, 15), (37, 12), (37, 26), (9, 37), (25, 3)]:
        tree2(t, x, G + 1, z, 7 + (x % 3), 'mangrove_log', 'mangrove', 3, dead=(x + z) % 2 == 0)
        for dx, dz in [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1)]:
            t.soft(x + dx, G + 1, z + dz, 'mangrove_roots' if t.r.random() < .6 else 'air')
            t.put(x + dx, G, z + dz, 'muddy_mangrove_roots')
    # ---- detail pass: weathered masonry, buttresses, cornices, framed windows, overgrowth
    t.trim = 'mossy_stone_brick'
    SM = [(S.bricks, 46), ('mossy_stone_bricks', 16), ('cracked_stone_bricks', 8), ('mossy_cobblestone', 6), ('tuff_bricks', 6)]
    retex(t, (0, F, 0, 40, 40, 40), S.bricks, SM, moss=[('mossy_cobblestone', 2), ('moss_block', 1)], ground=F + 1)
    retex(t, (0, 0, 0, 40, F - 1, 40), S.bricks, [(S.bricks, 60), ('mossy_stone_bricks', 10), ('cracked_stone_bricks', 10), ('cobblestone', 4)])
    ring_trim(t, 12, 12, 28, 28, F + 10, 'mossy_stone_brick', 'top')
    ring_trim(t, 12, 12, 28, 28, G + 1, 'mossy_stone_brick', 'bottom')
    for u in (14, 18, 22, 26):
        for x, z, o in [(u, 12, 'north'), (u, 28, 'south'), (12, u, 'west'), (28, u, 'east')]:
            if not (o == 'north' and 17 <= u <= 23):
                buttress(t, x, z, o, G + 1, F + 9 - G, 'mossy_stone_bricks', 'mossy_stone_brick', 2, None)
    for x, z in [(12, 12), (28, 12), (12, 28), (28, 28)]:
        t.put(x, F + 16, z, prop('bat_gargoyle', 'north' if z == 12 else 'south'))
    for c in (16, 24):
        for ax, fx, o in [('x', 28, 1), ('z', 12, -1), ('z', 28, 1)]:
            t.lancet(ax, fx, c, F + 4, 4, S.pane, 1, 'chiseled_stone_bricks', o, 'mossy_stone_bricks')
    # entrance: an iron gate, gargoyles and a broken arch over the trench
    for x in range(19, 22):
        t.put(x, F + 1, 12, 'iron_bars' if x != 20 else 'air')
    for x in (17, 23):
        pinnacle(t, x, G + 2, 4, 'mossy_stone_brick_wall', S.lantern('north'), 2, 'chiseled_stone_bricks')
    for x in range(17, 24):
        t.put(x, G + 5, 4, 'mossy_stone_bricks' if x in (17, 23) else stairs('mossy_stone_brick', 'west' if x < 20 else 'east', 'top') if x in (18, 22) else 'chiseled_stone_bricks' if x == 20 else 'mossy_stone_bricks')
    t.air(17, G + 2, 4, 17, G + 4, 4) if False else None
    for x in (17, 23):
        t.fill(x, G + 2, 4, x, G + 4, 4, 'mossy_stone_bricks')
    # ruined graveyard wall, fences and rubble
    ruin_wall(t, 1, 22, 1, 39, G + 1, 4, 'mossy')
    ruin_wall(t, 30, 39, 39, 39, G + 1, 3, 'mossy')
    ruin_wall(t, 39, 10, 39, 30, G + 1, 4, 'mossy')
    for x, z in [(9, 30), (33, 28), (29, 8), (8, 9)]:
        rubble(t, x, G + 1, z, 2.2, ['mossy_cobblestone', 'cobblestone_slab|type=bottom', 'mossy_stone_brick_stairs|facing=north', 'mossy_stone_bricks', S.bricks])
    for x, z in [(3, 28), (6, 34), (34, 15), (33, 22)]:
        t.put(x, G + 1, z, 'mossy_cobblestone_wall'); t.put(x, G + 2, z, S.lantern('north'))
    overgrow(t, (0, F, 0, 40, 40, 40), .12, 'vine', 3)
    scatter(t, 0, 0, 40, 40, G, ['short_grass', 'fern', 'large_fern|upper', 'brown_mushroom', 'red_mushroom', 'dead_bush', 'tall_grass|upper'], .12,
            on=('grass_block', 'moss_block', 'mud'))
    # crypt: pillars with bone capitals, a bone throne for the Gorged One, green fire
    for (px, pz) in t.last_pillars:
        for dx, dz, f in [(-1, 0, 'east'), (2, 0, 'west'), (0, -1, 'south'), (1, -1, 'south'), (0, 2, 'north'), (1, 2, 'north'), (-1, 1, 'east'), (2, 1, 'west')]:
            t.soft(px + dx, 1, pz + dz, stairs('mossy_stone_brick', f))
            t.soft(px + dx, 9, pz + dz, stairs('mossy_stone_brick', f, 'top'))
        t.put(px - 1, 5, pz, skull_w := 'skeleton_wall_skull|facing=west')
    t.fill(18, 1, 26, 22, 1, 28, 'bone_block')
    t.put(20, 2, 28, prop('velvet_throne', 'north'))
    for x in (18, 22):
        t.fill(x, 2, 28, x, 4, 28, 'bone_block')
        t.put(x, 5, 28, 'skeleton_skull|rotation=8')
        t.put(x, 2, 27, 'soul_campfire|lit=true')
    for x, z in [(12, 12), (28, 12), (12, 28), (28, 28)]:
        t.put(x, 1, z, 'mossy_stone_bricks'); t.put(x, 2, z, 'soul_campfire|lit=true')
    overgrow(t, (2, 1, 2, 38, 9, 38), .05, 'glow_lichen')
    return t


def lilin_spire():
    Li = L['lilin']
    t = T('lilin_spire', 29, 76, 29, 0, 31)
    cx = cz = 14
    for x in range(29):
        for z in range(29):
            t.put(x, 0, z, 'grass_block')
    # moon pond in the south-east and a herb garden in the west
    t.disk(22, 0, 22, 5, 'water')
    t.ring(22, 0, 22, 5.8, 'calcite', 1)
    for (x, z) in [(20, 21), (23, 24), (24, 20), (21, 25)]:
        t.put(x, 1, z, 'lily_pad')
    t.put(22, 1, 22, 'amethyst_block')
    t.put(22, 2, 22, Li.lantern('north'))
    for x in range(2, 9):
        for z in range(4, 11):
            if (x + z) % 2:
                t.put(x, 0, z, 'farmland|moisture=7')
                t.put(x, 1, z, t.r.choice(['allium', 'blue_orchid', 'azure_bluet']))
    # flared base and tower shaft
    H = 44
    for y in range(1, 5):
        t.disk(cx, y, cz, 6.5 - y * .5, Li.bricks)
    t.cyl(cx, 1, cz, H, 4.6, Li.bricks, 1.3)
    for y in range(1, H + 1):
        t.disk(cx, y, cz, 3.4, 'air')
    t.disk(cx, 0, cz, 4, 'polished_blackstone')
    for y in range(1, H + 1, 6):
        t.ring(cx, y, cz, 4.6, 'amethyst_block' if y % 12 == 1 else 'purpur_block', 1.3)
    # spiral stair and landings
    cells = t.ring_cells(cx, cz, 3)
    t.spiral(cells, 1, H - 1, 'purpur', 'purpur_block')
    for y in (11, 21, 31):
        t.disk(cx, y, cz, 2.1, 'purpur_block')
        t.put(cx, y + 1, cz, ['lectern|facing=north', 'brewing_stand', 'enchanting_table'][(y // 10) % 3])
        t.chandelier(cx, y + 8, cz, Li.lantern('north'), 1)
    t.chest(cx + 1, 12, cz, 'lilin_spire', 'west')
    # windows spiralling around the shaft
    for i in range(14):
        a = i * 2.2
        y = 4 + i * 3
        x, z = cx + round(math.cos(a) * 4.4), cz + round(math.sin(a) * 4.4)
        t.put(x, y, z, Li.pane)
        t.put(x, y + 1, z, Li.pane)
    # door to the south
    t.air(cx, 1, cz + 4, cx, 2, cz + 6)
    t.put(cx, 1, cz + 7, stairs(Li.brick, 'north'))
    t.put(cx, 3, cz + 5, 'amethyst_block')
    t.put(cx - 1, 3, cz + 6, Li.lantern('south')); t.put(cx + 1, 3, cz + 6, Li.lantern('south'))
    # corbelled ritual platform
    P = H + 1
    for i, r in enumerate((5.5, 6.5, 7.5)):
        t.ring(cx, P - 3 + i, cz, r, Li.bricks, 1.2)
    t.disk(cx, P, cz, 8.5, 'purpur_block')
    t.ring(cx, P, cz, 8.5, Li.bricks, 1)
    t.ring(cx, P + 1, cz, 8.5, slab(Li.brick), 1)
    t.disk(cx, P, cz, 6, 'polished_blackstone')
    t.ring(cx, P, cz, 6, 'crying_obsidian', .9)
    t.ring(cx, P, cz, 3.6, 'amethyst_block', .9)
    t.put(cx, P, cz - 3, 'air')
    t.altar(cx, P, cz, 'purpur_block', None, 'purple', None, 'purple_carpet')
    for i in range(6):
        a = i * math.pi / 3
        x, z = cx + round(math.cos(a) * 7), cz + round(math.sin(a) * 7)
        t.fill(x, P + 1, z, x, P + 4, z, 'crying_obsidian' if i % 2 else 'obsidian')
        t.put(x, P + 5, z, Li.lantern('north'))
        t.put(x, P + 6, z, 'end_rod')
    # stair arrives through a hatch
    t.air(cx + 3, P, cz, cx + 3, P + 2, cz)
    for x, z in t.ring_cells(cx, cz, 3)[:4]:
        t.air(x, P, z, x, P + 1, z)
    # halo of amethyst above
    t.ring(cx, P + 9, cz, 4, Li.glass, .8)
    for i in range(4):
        a = i * math.pi / 2 + .4
        x, z = cx + round(math.cos(a) * 4), cz + round(math.sin(a) * 4)
        t.fill(x, P + 5, z, x, P + 8, z, 'iron_chain')
    t.post(cx - 3, 1, cz + 9, 'vesper')
    # ---- detail pass: buttress fins, corbelled galleries, a witch-hat over the ritual crown
    t.trim = Li.brick
    retex(t, (0, 1, 0, 28, H, 28), Li.bricks, [(Li.bricks, 70), ('polished_blackstone_bricks', 5), ('cracked_polished_blackstone_bricks', 3), ('obsidian', 2), ('amethyst_block', 1)],
          moss=[('mossy_cobblestone', 1), ('cobblestone', 1)], ground=1)
    for i in range(8):
        a = i * math.pi / 4 + math.pi / 8
        ox, oz = math.cos(a), math.sin(a)
        for k, top in ((5, 16), (6, 9), (7, 4)):
            x, z = cx + round(ox * k), cz + round(oz * k)
            t.fill(x, 1, z, x, top, z, Li.bricks if k < 7 else 'polished_blackstone_bricks')
            f = ('west' if ox > 0 else 'east') if abs(ox) > abs(oz) else ('north' if oz > 0 else 'south')
            t.put(x, top + 1, z, stairs(Li.brick, f))
        x, z = cx + round(ox * 5), cz + round(oz * 5)
        t.put(x, 18, z, 'polished_blackstone_wall')
        t.put(x, 19, z, Li.lantern('north'))
    for y in (16, 30):
        for (x, z) in t.ring_cells(cx, cz, 5.6):
            dx, dz = x - cx, z - cz
            f = ('west' if dx > 0 else 'east') if abs(dx) >= abs(dz) else ('north' if dz > 0 else 'south')
            t.soft(x, y, z, stairs('polished_blackstone_brick', f, 'top'))
            t.soft(x, y + 1, z, 'polished_blackstone_bricks')
            t.soft(x, y + 2, z, 'polished_blackstone_wall')
        t.air(cx + 4, y + 1, cz - 1, cx + 4, y + 2, cz + 1) if False else None
    # crown: pinnacles on the parapet and a tall slate witch-hat on six piers
    for i in range(12):
        a = i * math.pi / 6
        x, z = cx + round(math.cos(a) * 8.5), cz + round(math.sin(a) * 8.5)
        t.put(x, P + 1, z, 'polished_blackstone_wall')
        if i % 2 == 0:
            t.put(x, P + 2, z, 'polished_blackstone_wall')
            t.put(x, P + 3, z, 'end_rod')
    t.cone(cx, P + 7, cz, 7.5, 16, 'deepslate_tiles', ['amethyst_block', 'lightning_rod'])
    for y in range(P + 7, P + 23):
        t.disk(cx, y, cz, max(0, 7.5 * (1 - (y - P - 7) / 16) - 1.3), 'air')
    t.ring(cx, P + 7, cz, 7.9, slab('deepslate_tile', 'top'), 1)
    t.chandelier(cx, P + 14, cz, Li.lantern('north'), 5)
    # landings furnished as a witch's study, alchemy, and a bedroom
    for y, items in ((11, [n('hemomancy_table'), n('alchemists_bench'), 'cauldron']), (21, ['bookshelf', 'chiseled_bookshelf|facing=west', 'brewing_stand']),
                     (31, [n('coffin'), prop('vanity_mirror', 'west'), prop('gothic_candelabra', 'west')])):
        for j, k in enumerate(items):
            t.put(cx - 1 + j, y + 1, cz - 1, k) if t.at(cx - 1 + j, y + 1, cz - 1) in (None, 'air') else None
        t.put(cx + 1, y + 1, cz + 1, 'purple_carpet')
    # garden: fenced herb beds, a well of moonwater, mushrooms
    for x in range(1, 11):
        t.put(x, 1, 3, 'dark_oak_fence'); t.put(x, 1, 11, 'dark_oak_fence')
    for z in range(3, 12):
        t.put(1, 1, z, 'dark_oak_fence'); t.put(10, 1, z, 'dark_oak_fence') if z != 7 else None
    for x, z in [(1, 3), (10, 3), (1, 11), (10, 11)]:
        t.put(x, 2, z, Li.lantern('north'))
    scatter(t, 0, 0, 28, 28, 0, ['short_grass', 'fern', 'allium', 'lily_of_the_valley', 'red_mushroom', 'brown_mushroom', 'lilac|upper', 'peony|upper'], .12, on=('grass_block',))
    for x, z in [(3, 24), (25, 4), (5, 18)]:
        tree2(t, x, 1, z, 6, 'birch_log', 'birch', 2.6)
    path(t, [(cx, 28), (cx, cz + 6)], 0, 0, [('gravel', 4), ('cobblestone', 1), (Li.bricks, 1)])
    # the head of the spiral: a last step and a hatch through the ritual platform over the final three cells, so the climb ends on the platform (round 8)
    c0, c1 = cells[(H - 1) % len(cells)], cells[H % len(cells)]
    t.put(c0[0], H, c0[1], stairs('purpur', 'east' if c1[0] > c0[0] else 'west' if c1[0] < c0[0] else 'south' if c1[1] > c0[1] else 'north'))
    for k in (H - 2, H - 1, H):
        c = cells[k % len(cells)]
        for y in range(H + 1, H + 5):
            t.put(c[0], y, c[1], 'air')
    return t


def draugr_barrow():
    Dr = L['draugr']
    G = 8
    t = T('draugr_barrow', 43, 30, 45, G, 41)
    t.terrain('grass_block', 'dirt', 'stone', 12)
    cx, cz = 21, 20
    # the mound
    for x in range(43):
        for z in range(45):
            d = math.hypot((x - cx) / 19, (z - cz) / 18)
            if d < 1:
                h = int(round(10 * math.sqrt(1 - d * d)))
                t.fill(x, G + 1, z, x, G + h, z, 'dirt')
                t.put(x, G + h, z, 'grass_block' if t.r.random() > .15 else 'coarse_dirt')
                if t.r.random() < .12:
                    t.put(x, G + h + 1, z, t.r.choice(['short_grass', 'fern', 'sweet_berry_bush|age=3']))
    # standing stones ring
    for i in range(16):
        a = i * math.pi / 8
        x, z = cx + round(math.cos(a) * 21), cz + round(math.sin(a) * 20)
        if not (0 <= z < 45):
            continue
        h = 3 + (i * 5) % 3
        t.fill(x, G + 1, z, x, G + h, z, 'tuff' if i % 2 else 'cobbled_deepslate')
        t.put(x, G + h + 1, z, 'cobbled_deepslate_wall' if i % 3 else Dr.lantern('north'))
    # inner halls: great hall x13..29 z8..28
    F = 1
    t.room(12, F, 7, 30, F + 10, 30, Dr.bricks, 'cobbled_deepslate', 'deepslate_tiles')
    t.room(3, F, 11, 12, F + 6, 26, Dr.bricks, 'cobbled_deepslate', 'deepslate_tiles')
    t.room(30, F, 11, 39, F + 6, 26, Dr.bricks, 'cobbled_deepslate', 'deepslate_tiles')
    for z in (15, 22):
        t.air(12, F + 1, z, 12, F + 3, z + 1)
        t.air(30, F + 1, z, 30, F + 3, z + 1)
    # pillars with braziers
    for z in range(10, 29, 4):
        for x in (16, 26):
            t.pillar(x, z, F + 1, F + 9, 'polished_basalt', 'cobbled_deepslate', 'chiseled_deepslate')
            t.put(x + (1 if x == 16 else -1), F + 5, z, Dr.lantern('east' if x == 16 else 'west'))
    for x in range(13, 30):
        for z in range(8, 30):
            if 17 <= x <= 25:
                t.put(x, F, z, 'polished_deepslate' if (z % 4) else 'red_nether_bricks')
            if x in (17, 25) and z % 2 == 0:
                t.put(x, F + 9, z, 'deepslate_tile_wall')
    # vaulted ribs
    for z in range(8, 30, 4):
        for x in range(13, 30):
            t.put(x, F + 9, z, 'polished_deepslate')
    # thrones on a dais at the north
    t.fill(15, F + 1, 8, 27, F + 1, 11, 'polished_blackstone_bricks')
    t.fill(15, F + 1, 12, 27, F + 1, 12, stairs('polished_blackstone_brick', 'north'))
    for x, k in [(18, 'side'), (21, 'king'), (24, 'side')]:
        t.put(x, F + 2, 9, stairs('cobbled_deepslate', 'north'))
        t.put(x, F + 3, 8, 'chiseled_deepslate')
        t.put(x - 1, F + 2, 9, 'cobbled_deepslate_wall'); t.put(x + 1, F + 2, 9, 'cobbled_deepslate_wall')
        if k == 'king':
            t.fill(x, F + 3, 8, x, F + 5, 8, 'chiseled_deepslate')
            t.put(x, F + 6, 8, 'skeleton_skull|rotation=8')
            t.put(x - 1, F + 4, 8, Dr.banner('south')); t.put(x + 1, F + 4, 8, Dr.banner('south'))
    t.chest(14, F + 2, 9, 'draugr_barrow', 'south')
    t.chest(28, F + 2, 9, 'draugr_barrow', 'south')
    t.altar(21, F, 17, 'polished_deepslate', 'polished_deepslate', 'red', 'cobbled_deepslate_wall')
    # weapon racks along the hall walls
    for z in range(10, 29, 3):
        t.put(13, F + 2, z, prop('weapon_rack', 'east'))
        t.put(29, F + 2, z, prop('weapon_rack', 'west'))
    # side chambers: sarcophagi rows
    for x0, f in ((4, 'east'), (31, 'west')):
        for z in range(12, 26, 3):
            for x in range(x0 + 1, x0 + 7):
                pass
            t.fill(x0 + 2, F + 1, z, x0 + 5, F + 1, z, 'polished_deepslate')
            t.fill(x0 + 2, F + 2, z, x0 + 5, F + 2, z, slab('deepslate_tile'))
            t.put(x0 + 1, F + 2, z, candle('red', 2, True))
        t.put(x0 + 4, F + 5, 18, Dr.lantern('north'))
        t.spawner(x0 + 4, F + 1, 25 if x0 == 4 else 13, 'skeleton')
        t.chest(x0 + 1 if x0 == 4 else x0 + 7, F + 1, 18, 'draugr_barrow', f)
    # dromos (entrance passage) from the south
    t.room(18, F, 30, 24, F + 5, 44, Dr.bricks, 'cobbled_deepslate', 'deepslate_tiles')
    t.air(19, F + 1, 30, 23, F + 4, 44)
    t.stair_run(19, F + 1, 44, 0, -1, 1, 'cobbled_deepslate', 5)
    t.air(19, F + 1, 44, 23, G + 6, 44)
    for z in range(31, 45):
        for x in range(19, 24):
            yy = F + min(G - F, max(0, z - 37))
            t.fill(x, F + 1, z, x, yy, z, 'cobbled_deepslate') if yy > F else None
    for z in range(37, 45):
        i = z - 37
        for x in range(19, 24):
            t.put(x, F + i, z, stairs('cobbled_deepslate', 'south'))
            t.air(x, F + i + 1, z, x, G + 5, z)
    for z in range(32, 44, 3):
        for x in (18, 24):
            t.fill(x, F + 1, z, x, F + 4, z, 'polished_basalt')
            t.put(x + (1 if x == 18 else -1), F + 3, z, Dr.lantern('north'))
    # grave goods: a decorated pot and a skull with a candle at the foot of every sarcophagus; burial niches in the dromos, a plinth with a pot and a skull
    # between the lantern posts, on both sides
    for z in range(12, 26, 3):
        t.put(10, F + 1, z, 'polished_deepslate'); t.put(10, F + 2, z, 'decorated_pot')
        t.put(37, F + 1, z, 'polished_deepslate'); t.put(37, F + 2, z, 'decorated_pot')
    for z in range(33, 44, 3):
        for x, sk in ((19, 3), (23, 13)):
            t.put(x, F + 1, z, 'polished_deepslate')
            t.put(x, F + 2, z, 'decorated_pot' if z % 2 else 'skeleton_skull|rotation=%d' % sk)
            t.put(x, F + 3, z, candle('red', 1, True)) if z % 2 == 0 else None
    # lintel facade at the mouth
    t.fill(17, G + 1, 41, 25, G + 4, 41, Dr.bricks)
    t.air(19, G + 1, 41, 23, G + 3, 41)
    t.fill(16, G + 5, 41, 26, G + 5, 41, 'polished_basalt')
    t.put(21, G + 4, 41, 'chiseled_deepslate')
    t.put(19, G + 4, 40, Dr.banner('north')); t.put(23, G + 4, 40, Dr.banner('north'))
    for x in (16, 26):
        t.fill(x, G + 1, 41, x, G + 6, 41, 'cobbled_deepslate')
        t.put(x, G + 7, 41, Dr.lantern('south'))
    t.post(21, G + 1, 43, 'vesper')
    # ---- detail pass: kerb of dry stone round the mound, cairns, a carved portal, a lit hall
    t.trim = 'cobbled_deepslate'
    for i in range(160):
        a = i * 2 * math.pi / 160
        x, z = cx + round(math.cos(a) * 19.3), cz + round(math.sin(a) * 18.3)
        if 0 <= z < 45 and not (17 <= x <= 25 and z > 35):
            t.put(x, G + 1, z, t.r.choice(['cobbled_deepslate', 'tuff', 'mossy_cobblestone', 'cobbled_deepslate', 'andesite']))
            if t.r.random() < .3:
                t.soft(x, G + 2, z, t.r.choice(['cobbled_deepslate_slab|type=bottom', 'tuff_slab|type=bottom', 'mossy_cobblestone_slab|type=bottom']))
    retex(t, (0, 0, 0, 42, G + 12, 44), Dr.bricks, [(Dr.bricks, 55), ('cobbled_deepslate', 12), ('deepslate_bricks', 10), ('cracked_deepslate_bricks', 8), ('tuff_bricks', 6)])
    for x in (16, 26):
        t.fill(x, G + 1, 42, x, G + 6, 42, 'cobbled_deepslate')
    for x in range(17, 26):
        t.put(x, G + 5, 42, stairs('cobbled_deepslate', 'north', 'top'))
        t.put(x, G + 6, 41, 'tuff_bricks' if x % 2 else 'chiseled_tuff_bricks')
    for x in (15, 27):
        t.fill(x, G + 1, 41, x, G + 3, 41, 'tuff')
        t.put(x, G + 4, 41, 'cobbled_deepslate_wall')
        t.put(x, G + 5, 41, n('bone_totem') + '|facing=south' if False else 'skeleton_skull|rotation=0')
    for x, z in [(5, 40), (37, 40), (3, 6), (39, 5)]:
        for y, k in ((1, 'cobbled_deepslate'), (2, 'tuff'), (3, 'cobbled_deepslate_wall')):
            t.put(x, G + y, z, k)
        t.put(x + 1, G + 1, z, 'cobbled_deepslate_slab|type=bottom')
        t.put(x, G + 4, z, Dr.lantern('north'))
    scatter(t, 0, 0, 42, 44, G, ['short_grass', 'short_grass', 'fern', 'cornflower', 'oxeye_daisy', 'sweet_berry_bush|age=3'], .1, on=('grass_block',))
    # hall: braziers between the pillars, shields of banners, a hearth before the thrones
    for z in range(10, 29, 4):
        for x in (18, 24):
            t.put(x, F + 1, z, 'cobbled_deepslate'); t.put(x, F + 2, z, 'campfire|lit=true')
    for z in range(12, 27, 4):
        t.put(13, F + 5, z, Dr.banner('east')); t.put(29, F + 5, z, Dr.banner('west'))
        t.put(13, F + 3, z, prop('hunting_spoils', 'east')); t.put(29, F + 3, z, prop('hunting_spoils', 'west'))
    for x in range(17, 26, 2):
        t.chandelier(x, F + 9, 20, Dr.lantern('north'), 2)
    overgrow(t, (12, F, 7, 30, F + 10, 44), .03, 'glow_lichen')
    return t


def frost_longhouse():
    Fr = L['frost']
    G = 12
    t = T('frost_longhouse', 48, 36, 48, G, 51)
    t.terrain('snow_block', 'dirt', 'stone', 14)
    for x in range(48):
        for z in range(48):
            if t.r.random() < .3:
                t.put(x, G, z, t.r.choice(['packed_ice', 'podzol', 'coarse_dirt', 'snow_block']))
            elif t.r.random() < .3:
                t.put(x, G + 1, z, 'snow|layers=1')
    # palisade
    for x in range(1, 47):
        for z in range(1, 47):
            if x in (1, 46) or z in (1, 46):
                h = 4 + (x + z) % 2
                t.fill(x, G + 1, z, x, G + h, z, RIME_LOG if (x + z) % 3 else 'stripped_spruce_log')
                t.put(x, G + h + 1, z, 'spruce_fence')
    t.air(21, G + 1, 46, 26, G + 6, 46)
    for x in (19, 28):
        t.fill(x, G + 1, 45, x + 1 if x == 19 else x, G + 9, 47, RIME_LOG)
        t.fill(x - 1, G + 7, 44, x + 2, G + 7, 47, RIME)
        t.walls(x - 1, G + 8, 44, x + 2, G + 8, 47, 'spruce_fence')
        t.put(x, G + 10, 45, Fr.lantern('south'))
    t.fill(19, G + 7, 46, 28, G + 7, 46, RIME)
    t.put(23, G + 6, 47, n('wolf_skull_trophy') + '|facing=south')
    t.put(24, G + 6, 47, n('wolf_skull_trophy') + '|facing=south')
    t.put(21, G + 5, 47, Fr.banner('south')); t.put(26, G + 5, 47, Fr.banner('south'))
    for z in range(30, 47):
        for x in (23, 24):
            t.put(x, G, z, 'packed_ice' if z % 2 else 'spruce_planks')
    # longhouse x8..39 z7..19
    x1, x2, z1, z2 = 8, 39, 7, 19
    t.fill(x1, G, z1, x2, G, z2, 'spruce_planks')
    t.walls(x1, G + 1, z1, x2, G + 5, z2, RIME)
    t.air(x1 + 1, G + 1, z1 + 1, x2 - 1, G + 12, z2 - 1)
    for x in range(x1, x2 + 1, 4):
        for z in (z1, z2):
            t.fill(x, G + 1, z, x, G + 5, z, RIME_LOG)
    for z in (z1, z2):
        for x in range(x1, x2 + 1):
            t.put(x, G + 5, z, 'stripped_spruce_log|axis=x')
            if x % 4 == 2:
                t.put(x, G + 3, z, Fr.pane)
    for x in (x1, x2):
        for z in range(z1, z2 + 1):
            t.put(x, G + 5, z, 'stripped_spruce_log|axis=z')
    t.gable(x1, z1, x2, z2, G + 6, 'x', 'spruce', 'spruce_planks', 1, 2, RIME, Fr.pane)
    # dragon-prow ridge ends with antlers
    for x, f in ((x1 - 2, 'west'), (x2 + 2, 'east')):
        t.put(x, G + 13, 13, 'stripped_spruce_log|axis=x')
        t.put(x, G + 14, 13, n('bone_totem') + '|facing=' + f)
        # crossed barge boards rising past the ridge (dragon-head gables)
        for k in range(0, 4):
            t.put(x, G + 14 + k, 13 - 1 - k, stairs('spruce', 'south', 'top') if k == 3 else 'stripped_spruce_log|axis=z')
            t.put(x, G + 14 + k, 13 + 1 + k, stairs('spruce', 'north', 'top') if k == 3 else 'stripped_spruce_log|axis=z')
    # doors: south centre and east end
    t.air(22, G + 1, z2, 25, G + 3, z2)
    t.fill(21, G + 4, z2 + 1, 26, G + 4, z2 + 2, 'spruce_slab')
    for x in (21, 26):
        t.fill(x, G + 1, z2 + 2, x, G + 3, z2 + 2, 'spruce_fence')
    t.air(x2, G + 1, 13, x2, G + 2, 13)
    # interior: long hearth, benches, furs, high seat
    for x in range(13, 35):
        t.put(x, G, 13, 'cobblestone')
        if x % 3 == 0:
            t.put(x, G + 1, 13, 'campfire|lit=true')
        else:
            t.put(x, G + 1, 13, 'cobblestone_slab')
        t.put(x, G + 1, 10, n('log_bench') + '|facing=south')
        t.put(x, G + 1, 16, n('log_bench') + '|facing=north')
        if x % 2:
            t.put(x, G + 1, 11, n('fur_rug') + '|facing=north'); t.put(x, G + 1, 15, n('fur_rug') + '|facing=north')
    for x in range(12, 36, 6):
        t.chandelier(x, G + 11, 13, n('antler_chandelier') + '|facing=north', 2)
        t.put(x, G + 3, z1 + 1, n('hunting_spoils') + '|facing=south')
        t.put(x + 2, G + 3, z2 - 1, n('wolf_skull_trophy') + '|facing=north')
        t.put(x + 1, G + 3, z1 + 1, Fr.banner('south'))
    t.fill(9, G + 1, 10, 11, G + 1, 16, FUR)
    t.put(9, G + 2, 13, n('velvet_throne') + '|facing=east')
    t.put(10, G + 2, 11, n('hide_drum') + '|facing=east'); t.put(10, G + 2, 15, n('hide_drum') + '|facing=east')
    t.put(9, G + 4, 13, n('wolf_skull_trophy') + '|facing=east')
    for z in (11, 15):
        t.put(9, G + 3, z, Fr.lantern('east'))
    t.chest(37, G + 1, 9, 'frost_longhouse', 'west')
    t.put(37, G + 1, 17, 'barrel|facing=up'); t.put(36, G + 1, 17, 'barrel|facing=up')
    t.post(24, G + 1, 25, 'fang')
    # round huts with conical fur roofs
    for hx, hz in ((10, 32), (37, 32), (10, 41)):
        t.cyl(hx, G + 1, hz, G + 3, 3.3, RIME, 1)
        t.air(hx, G + 1, hz + 3, hx, G + 2, hz + 3)
        t.disk(hx, G, hz, 3, 'spruce_planks')
        t.cone(hx, G + 4, hz, 4.4, 6, FUR, n('bone_totem') + '|facing=south', 'air')
        t.put(hx, G + 1, hz - 1, 'red_bed|facing=north,part=foot')
        t.put(hx, G + 1, hz - 2, 'red_bed|facing=north,part=head')
        t.put(hx + 2, G + 1, hz, Fr.lantern('west'))
    # drying racks, totems and weapon racks around a yard fire
    t.disk(24, G, 31, 2.5, 'cobblestone')
    t.put(24, G + 1, 31, 'campfire|lit=true')
    for a in range(6):
        x, z = 24 + round(math.cos(a) * 4), 31 + round(math.sin(a) * 4)
        t.put(x, G + 1, z, n('log_bench') + '|facing=north')
    for x, z in [(17, 26), (31, 26), (17, 37), (31, 38)]:
        t.put(x, G + 1, z, n('bone_totem') + '|facing=south')
        t.put(x, G + 2, z, Fr.lantern('south'))
    for x in range(15, 21):
        t.put(x, G + 1, 40, 'spruce_fence'); t.put(x, G + 2, 40, 'spruce_fence'); t.put(x, G + 3, 40, 'spruce_slab')
        t.put(x, G + 2, 41, n('hunting_spoils') + '|facing=south') if x % 2 else None
    for z in range(26, 30):
        t.put(44, G + 1, z, prop('weapon_rack', 'west'))
    # ---- Hrodulf's ice hall below: entrance hut in the east, a stair down
    t.walls(39, G + 1, 21, 44, G + 4, 25, 'cobbled_deepslate')
    t.air(40, G + 1, 22, 43, G + 4, 24)
    t.air(41, G + 1, 21, 42, G + 3, 21)
    t.hip(39, 21, 44, 25, G + 5, 'spruce', 'spruce_planks', 1, 1)
    t.stair_run(41, G, 22, 0, 1, 11, 'cobbled_deepslate', 2, 'cobbled_deepslate', True)
    t.walls(40, 1, 21, 43, G - 1, 34, 'packed_ice')
    t.air(41, 1, 22, 42, G - 1, 33)
    t.stair_run(41, G, 22, 0, 1, 11, 'cobbled_deepslate', 2, 'cobbled_deepslate', True)
    t.air(41, 2, 33, 42, 4, 35)
    t.fill(41, 1, 33, 42, 1, 35, 'packed_ice')
    # arena x6..37 z24..46
    t.room(9, 0, 22, 37, 11, 46, 'packed_ice', 'blue_ice', 'packed_ice')
    def ice(x, z):
        d = math.hypot(x - 23, z - 34)
        return FROST if int(d) % 4 == 0 else 'blue_ice' if (x + z) % 3 else 'packed_ice'
    t.arena(10, 23, 36, 45, 1, ice, 'blue_ice', 9, cover=4)
    t.fill(10, 0, 23, 36, 0, 45, 'packed_ice')
    t.air(37, 2, 33, 37, 4, 35)
    t.air(38, 2, 33, 40, 4, 35)
    t.fill(38, 1, 33, 40, 1, 35, 'packed_ice')
    for i in range(60):
        x, z = t.r.randrange(10, 37), t.r.randrange(23, 46)
        t.put(x, 10, z, 'pointed_dripstone|thickness=tip,vertical_direction=down')
    for x in range(12, 36, 7):
        for z in range(25, 45, 7):
            t.chandelier(x, 10, z, Fr.lantern('north'), 1)
    t.altar(23, 1, 43, FROST, FROST_S, 'light_blue', 'cobbled_deepslate_wall')
    t.chest(12, 2, 44, 'frost_lair', 'east')
    t.chest(34, 2, 44, 'frost_lair', 'west')
    for z in (26, 31, 37, 42):
        t.put(10, 2, z, Fr.banner('east'))
    t.lair(23, 2, 33, 2)
    # ---- detail pass: stone footing, timber posts, shingle mix, carved doorway, yard life
    t.trim = 'spruce'
    retex_shapes(t, (0, G + 6, 0, 47, G + 16, 47), 'spruce', [('spruce', 12), ('dark_oak', 1)])
    for x in range(x1 - 1, x2 + 2):
        for z in (z1 - 1, z2 + 1):
            t.soft(x, G + 1, z, stairs('cobblestone', 'south' if z == z1 - 1 else 'north'))
    for z in range(z1, z2 + 1):
        for x in (x1 - 1, x2 + 1):
            t.soft(x, G + 1, z, stairs('cobblestone', 'east' if x == x1 - 1 else 'west'))
    for x in range(x1, x2 + 1, 4):
        for z in (z1, z2):
            t.put(x, G + 1, z, 'cobblestone')
            t.soft(x, G + 6, z + (-1 if z == z1 else 1), stairs('spruce', 'south' if z == z1 else 'north', 'top'))
    for x in (21, 26):
        t.put(x, G + 4, z2 + 2, 'stripped_spruce_log')
        t.put(x, G + 5, z2 + 2, n('wolf_skull_trophy') + '|facing=south')
    t.fill(22, G + 4, z2, 25, G + 4, z2, 'stripped_spruce_log|axis=x')
    for x in (21, 26):
        t.put(x, G + 2, z2 + 2, Fr.lantern('south'))
    for x in range(8, 40, 3):
        t.soft(x, G + 1, z1 - 1, t.r.choice(['spruce_slab|type=bottom', 'barrel|facing=up', 'air', 'air']))
    # snowy yard: woodpiles, sledges, racks of hides, ice-fishing holes and pines
    for x, z in [(5, 22), (6, 22), (5, 23), (40, 37), (41, 37)]:
        t.put(x, G + 1, z, 'spruce_log|axis=x'); t.put(x, G + 2, z, 'spruce_log|axis=x') if (x + z) % 2 else None
    for x, z in [(4, 13), (43, 13), (4, 44), (43, 44), (15, 26), (33, 44)]:
        tree2(t, x, G + 1, z, 8, 'spruce_log', 'spruce', 2.6)
    scatter(t, 2, 2, 45, 45, G, ['snow|layers=1', 'snow|layers=2', 'fern', 'sweet_berry_bush|age=1', 'short_grass'], .1,
            on=('snow_block', 'podzol', 'coarse_dirt'))
    overgrow(t, (8, 1, 22, 37, 11, 46), .03, 'glow_lichen')
    for x, z in [(11, 25), (35, 25), (11, 44), (35, 44)]:
        t.put(x, 1, z, 'packed_ice'); t.put(x, 2, z, Fr.lantern('north'))
    return t


reg(strigoi_crypt, 'overworld', ['minecraft:swamp', 'minecraft:mangrove_swamp', 'minecraft:dark_forest'], 'none', 40, 16, 30310002, cuts=(6, 13, 20))
reg(lilin_spire, 'overworld', ['minecraft:birch_forest', 'minecraft:old_growth_birch_forest', 'minecraft:flower_forest', 'minecraft:cherry_grove', 'minecraft:swamp'],
    'beard_box', 36, 12, 30310003, cuts=(14, 30, 48))
reg(draugr_barrow, 'overworld', ['minecraft:plains', 'minecraft:meadow', 'minecraft:windswept_hills', 'minecraft:taiga'], 'none', 36, 12, 30310004, cuts=(8, 13))
reg(frost_longhouse, 'overworld', ['minecraft:snowy_taiga', 'minecraft:snowy_plains', 'minecraft:grove', 'minecraft:taiga', 'minecraft:old_growth_spruce_taiga'],
    'none', 40, 16, 30310005, cuts=(6, 14, 20))


def mound(t, cx, cz, rx, rz, h, y0, top='grass_block', body='dirt', hollow=None):
    for x in range(cx - rx, cx + rx + 1):
        for z in range(cz - rz, cz + rz + 1):
            d = math.hypot((x - cx) / rx, (z - cz) / rz)
            if d < 1:
                hh = int(round(h * math.sqrt(1 - d * d)))
                for y in range(y0, y0 + hh):
                    t.soft(x, y, z, body)
                if hh:
                    t.soft(x, y0 + hh - 1, z, top)


def tent(t, x1, z1, x2, z2, y, cloth, axis='x', pole='spruce_fence'):
    """A-frame hide tent; ridge along axis."""
    if axis == 'x':
        w = (z2 - z1) // 2
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                hh = w - abs(z - (z1 + z2) / 2) + 1
                t.put(x, y + int(hh), z, cloth(x, z) if callable(cloth) else cloth)
                if x in (x1 + 1, x2 - 1):
                    pass
        for x in (x1, x2):
            t.fill(x, y + 1, (z1 + z2) // 2, x, y + w + 1, (z1 + z2) // 2, pole)
    else:
        w = (x2 - x1) // 2
        for z in range(z1, z2 + 1):
            for x in range(x1, x2 + 1):
                hh = w - abs(x - (x1 + x2) / 2) + 1
                t.put(x, y + int(hh), z, cloth(x, z) if callable(cloth) else cloth)
        for z in (z1, z2):
            t.fill((x1 + x2) // 2, y + 1, z, (x1 + x2) // 2, y + w + 1, z, pole)


def moonhowl_circle():
    M = L['moonhowl']
    t = T('moonhowl_circle', 41, 24, 41, 0, 61)
    cx = cz = 20
    for x in range(41):
        for z in range(41):
            d = math.hypot(x - cx, z - cz)
            k = 'grass_block'
            if d < 16:
                k = 'smooth_stone' if d > 14.5 else 'calcite' if (x + z) % 7 == 0 else 'grass_block' if t.r.random() < .35 else 'moss_block'
            t.put(x, 0, z, k)
            if k == 'grass_block' and t.r.random() < .18:
                t.put(x, 1, z, t.r.choice(['short_grass', 'oxeye_daisy', 'azure_bluet', 'lily_of_the_valley', 'short_grass']))
    t.ring(cx, 0, cz, 15.5, M.bricks, 1)
    # crescent moon mosaic
    for x in range(cx - 7, cx + 8):
        for z in range(cz - 7, cz + 8):
            a = math.hypot(x - cx, z - cz)
            b = math.hypot(x - cx - 2.5, z - cz + 1.5)
            if a < 7 and b > 5.5:
                t.put(x, 0, z, 'diorite' if a < 6 else M.bricks)
            elif a < 7:
                t.put(x, 0, z, 'polished_deepslate' if a > 5.5 else 'deepslate_tiles')
    # raised dais
    for r, k in ((4.5, slab(M.brick)), (3.5, M.bricks), (2.5, M.bricks)):
        t.disk(cx, 1 if r > 4 else 1 if r > 3 else 2, cz, r, k)
    t.disk(cx, 2, cz, 3.5, slab(M.brick))
    t.disk(cx, 2, cz, 2.5, M.bricks)
    t.disk(cx, 3, cz, 1.6, 'calcite')
    t.put(cx, 4, cz, n('howl_stone'))
    for dx, dz in [(3, 0), (-3, 0), (0, 3), (0, -3)]:
        t.put(cx + dx, 3, cz + dz, M.lantern('north'))
    # trilithons and menhirs
    for i in range(6):
        a = i * math.pi / 3 + math.pi / 6
        ox, oz = math.cos(a), math.sin(a)
        tx, tz = -oz, ox
        for s in (-2, 2):
            x, z = cx + round(ox * 12.5 + tx * s), cz + round(oz * 12.5 + tz * s)
            t.fill(x, 1, z, x, 7, z, 'calcite' if (i + s) % 2 else 'diorite')
            t.put(x, 4, z, M.bricks)
        for s in range(-3, 4):
            x, z = cx + round(ox * 12.5 + tx * s), cz + round(oz * 12.5 + tz * s)
            t.put(x, 8, z, 'polished_diorite')
        x, z = cx + round(ox * 12.5), cz + round(oz * 12.5)
        t.chandelier(x, 7, z, M.lantern('north'), 1)
        a2 = a + math.pi / 6
        x, z = cx + round(math.cos(a2) * 13.5), cz + round(math.sin(a2) * 13.5)
        h = 3 + i % 2
        t.fill(x, 1, z, x, h, z, 'tuff' if i % 2 else 'calcite')
        t.put(x, h + 1, z, M.lantern('north'))
    # processional avenue to the south
    for z in range(36, 41):
        for x in (19, 20, 21):
            t.put(x, 0, z, M.bricks if x == 20 else 'smooth_stone')
    for z in (37, 40):
        for x in (17, 23):
            t.fill(x, 1, z, x, 2, z, 'calcite')
            t.put(x, 3, z, M.lantern('south'))
    # den: an earthen burrow in the north-east
    mound(t, 33, 7, 6, 5, 5, 1, 'grass_block', 'coarse_dirt')
    t.air(30, 1, 5, 36, 3, 9)
    t.fill(30, 0, 5, 36, 0, 9, 'podzol')
    t.air(33, 1, 10, 33, 2, 12)
    for x in range(31, 36):
        t.put(x, 1, 7, n('fur_rug') + '|facing=north')
    t.put(31, 1, 5, n('wolf_skull_trophy') + '|facing=south')
    t.put(35, 1, 5, n('hunting_spoils') + '|facing=south')
    t.put(36, 1, 8, 'bone_block')
    t.put(30, 1, 8, 'skeleton_skull|rotation=4')
    t.chest(34, 1, 5, 'moonhowl_den', 'south')
    t.put(33, 3, 7, M.lantern('north'))
    t.post(20, 1, 30, 'fang')
    # ---- detail pass: weathered megaliths, offerings, druid cauldron, wild meadow
    retex(t, (0, 1, 0, 40, 9, 40), ('calcite', 'diorite'), [('calcite', 30), ('diorite', 20), ('polished_diorite', 6), ('tuff', 8), ('andesite', 6)])
    overgrow(t, (0, 1, 0, 40, 9, 40), .1, 'vine', 2)
    for i in range(6):
        a = i * math.pi / 3 + math.pi / 6
        x, z = cx + round(math.cos(a) * 12.5), cz + round(math.sin(a) * 12.5)
        t.put(x, 9, z, 'polished_diorite_slab|type=bottom')
        x, z = cx + round(math.cos(a) * 10), cz + round(math.sin(a) * 10)
        t.put(x, 1, z, prop('bone_totem', 'south'))
        t.put(x, 0, z, M.bricks)
    for dx, dz in [(2, 2), (-2, 2), (2, -2), (-2, -2)]:
        t.put(cx + dx, 3, cz + dz, candle('light_blue', 2, False))
    t.put(cx + 6, 1, cz - 5, n('druids_cauldron'))
    t.put(cx - 6, 1, cz - 5, prop('hide_drum', 'east'))
    t.put(cx - 6, 1, cz + 5, prop('hide_drum', 'east'))
    t.put(cx + 6, 1, cz + 5, prop('wolf_skull_trophy', 'west')) if False else t.put(cx + 6, 1, cz + 5, 'skeleton_skull|rotation=12')
    scatter(t, 0, 0, 40, 40, 0, ['short_grass', 'short_grass', 'tall_grass|upper', 'oxeye_daisy', 'azure_bluet', 'cornflower', 'lily_of_the_valley', 'fern'], .2,
            on=('grass_block', 'moss_block'))
    for x, z in [(3, 4), (37, 30), (4, 35), (30, 38)]:
        tree2(t, x, 1, z, 7, 'spruce_log', 'spruce', 2.4, (x + z) % 2 == 0)
    for x, z in [(10, 3), (34, 20), (6, 22)]:
        bush(t, x, 1, z, 'azalea', 1.3)
    return t


def bloodmaw_camp():
    B = L['bloodmaw']
    G = 6
    t = T('bloodmaw_camp', 48, 26, 48, G, 71)
    t.terrain('red_sand', 'terracotta', 'red_sandstone', 10)
    for x in range(48):
        for z in range(48):
            r = t.r.random()
            t.put(x, G, z, 'coarse_dirt' if r < .3 else 'red_sand' if r < .7 else 'orange_terracotta' if r < .8 else 'packed_mud')
    # spiked palisade with outward stakes
    for x in range(1, 47):
        for z in range(1, 47):
            if x in (1, 46) or z in (1, 46):
                h = 3 + (x * 3 + z) % 2
                t.fill(x, G + 1, z, x, G + h, z, 'stripped_acacia_log')
                t.put(x, G + h + 1, z, 'pointed_dripstone|thickness=tip,vertical_direction=up')
                if (x + z) % 3 == 0:
                    ox = -1 if x == 1 else 1 if x == 46 else 0
                    oz = -1 if z == 1 else 1 if z == 46 else 0
                    t.put(x + ox, G + 1, z + oz, 'acacia_fence')
                    t.put(x + ox, G + 2, z + oz, 'pointed_dripstone|thickness=tip,vertical_direction=up')
    # skull gate (south)
    t.air(21, G + 1, 46, 26, G + 6, 47)
    for x in (20, 27):
        t.fill(x, G + 1, 46, x, G + 8, 46, 'bone_block')
        t.put(x, G + 9, 46, 'skeleton_skull|rotation=0')
        t.put(x, G + 6, 47, B.banner('south'))
        t.put(x, G + 9, 45, B.lantern('south'))
    t.fill(20, G + 7, 46, 27, G + 7, 46, 'bone_block|axis=x')
    for x in range(21, 27):
        t.put(x, G + 6, 46, 'iron_chain') if x % 2 else None
        t.put(x, G + 8, 46, 'skeleton_skull|rotation=0') if x % 2 == 0 else None
    for z in range(30, 48):
        for x in (23, 24):
            t.put(x, G, z, 'packed_mud')
    # fighting pit (Fenrath), floor at y=0
    P = 0
    t.room(13, P, 13, 34, G, 34, B.bricks, 'packed_mud', False)
    t.air(14, P + 1, 14, 33, G + 6, 33)
    def pit(x, z):
        d = math.hypot(x - 23.5, z - 23.5)
        return 'red_sand' if d < 4 else 'packed_mud' if int(d) % 3 else B.bricks
    t.arena(14, 14, 33, 33, P, pit, 'bone_block', 7, cover=3, cap='skeleton_skull|rotation=0')
    for x in range(13, 35):
        for z in range(13, 35):
            if x in (13, 34) or z in (13, 34):
                t.put(x, G + 1, z, 'pointed_dripstone|thickness=tip,vertical_direction=up' if (x + z) % 2 else 'acacia_fence')
    for x in range(15, 33, 3):
        t.put(x, P + 4, 14, B.banner('south'))
        t.put(x, P + 4, 33, B.banner('north'))
    for z in range(16, 33, 5):
        t.put(14, P + 3, z, B.lantern('east'))
        t.put(33, P + 3, z, B.lantern('west'))
    # ramp down from the north
    t.air(22, P + 1, 7, 25, G + 4, 13)
    t.stair_run(22, G, 7, 0, 1, 7, 'cut_red_sandstone' if False else 'red_sandstone', 4, 'red_sandstone', True)
    t.air(22, P + 1, 13, 25, P + 4, 14)
    for z in range(7, 14):
        t.fill(21, P + 1, z, 21, G + 1, z, B.bricks)
        t.fill(26, P + 1, z, 26, G + 1, z, B.bricks)
    t.lair(23, P + 1, 23, 5)
    # cages with bones
    for cx, cz in [(5, 20), (5, 26), (42, 22)]:
        t.walls(cx - 1, G + 1, cz - 1, cx + 1, G + 3, cz + 1, 'iron_bars')
        t.fill(cx - 1, G + 4, cz - 1, cx + 1, G + 4, cz + 1, 'acacia_slab')
        t.put(cx, G + 1, cz, t.r.choice(['skeleton_skull|rotation=3', 'bone_block']))
        t.put(cx, G + 1, cz, 'air') if t.r.random() < .3 else None
    # hide tents
    cloth = lambda x, z: 'orange_wool' if (x + z) % 5 else 'brown_wool'
    for x1, z1 in [(4, 4), (36, 4), (4, 34), (36, 34)]:
        tent(t, x1, z1, x1 + 7, z1 + 6, G, cloth, 'x')
        t.put(x1 + 2, G + 1, z1 + 3, 'red_bed|facing=east,part=foot')
        t.put(x1 + 3, G + 1, z1 + 3, 'red_bed|facing=east,part=head')
        t.put(x1 + 5, G + 1, z1 + 3, B.lantern('west'))
    # warlord's tent (north centre)
    tent(t, 17, 2, 30, 10, G, lambda x, z: 'red_wool' if (x + z) % 4 else 'orange_wool', 'x', 'bone_block')
    t.fill(18, G, 3, 29, G, 9, 'packed_mud')
    t.fill(18, G + 1, 4, 18, G + 1, 8, n('fur_block'))
    t.put(19, G + 1, 6, n('velvet_throne') + '|facing=east')
    t.put(19, G + 2, 4, B.banner('east'))
    t.chest(20, G + 1, 4, 'bloodmaw_camp', 'south')
    t.chest(20, G + 1, 8, 'bloodmaw_camp', 'north')
    t.put(28, G + 1, 6, n('hide_drum') + '|facing=west')
    # totems, skull piles, meat racks, bonfires
    for x, z in [(10, 14), (37, 14), (10, 33), (37, 33), (8, 40), (39, 40)]:
        t.fill(x, G + 1, z, x, G + 2, z, 'bone_block')
        t.put(x, G + 3, z, n('bone_totem') + '|facing=south')
        t.put(x, G + 4, z, B.lantern('south'))
    for x, z in [(30, 41), (16, 41), (42, 12)]:
        t.put(x, G + 1, z, 'bone_block'); t.put(x + 1, G + 1, z, 'bone_block|axis=x')
        t.put(x, G + 2, z, 'skeleton_skull|rotation=' + str(t.r.randrange(16)))
        t.put(x + 1, G + 2, z, 'skeleton_skull|rotation=' + str(t.r.randrange(16)))
    for x, z in [(10, 24), (37, 28)]:
        t.disk(x, G, z, 2, 'magma_block')
        t.put(x, G + 1, z, 'campfire|lit=true')
        for dx, dz in [(2, 0), (-2, 0)]:
            t.put(x + dx, G + 1, z + dz, n('log_bench') + '|facing=' + ('west' if dx > 0 else 'east'))
    for x in range(30, 35):
        t.put(x, G + 1, 40, 'acacia_fence'); t.put(x, G + 2, 40, 'acacia_fence'); t.put(x, G + 3, 40, 'acacia_slab')
        t.put(x, G + 2, 41, n('hunting_spoils') + '|facing=south')
    for z in range(16, 30, 3):
        t.put(44, G + 1, z, prop('weapon_rack', 'west'))
    t.post(23, G + 1, 40, 'fang')
    # ---- detail pass: hide awnings, bone arches over the pit, skull poles, trophies, drums
    retex(t, (0, 0, 0, 47, G + 1, 47), B.bricks, [(B.bricks, 50), ('packed_mud', 10), ('mud_bricks', 10), ('red_sandstone', 6), ('terracotta', 4)])
    for x, z in [(13, 13), (34, 13), (13, 34), (34, 34)]:
        t.fill(x, G + 1, z, x, G + 7, z, 'bone_block')
        t.put(x, G + 8, z, 'skeleton_skull|rotation=0')
        t.put(x, G + 6, z + (1 if z == 13 else -1), B.banner('south' if z == 13 else 'north'))
    for i in range(14, 34):
        y = G + 6 + int(2 * math.sin((i - 13) / 21 * math.pi))
        t.put(i, y, 23, 'bone_block|axis=x')
        t.put(23, y, i, 'bone_block|axis=z')
    t.chandelier(23, G + 7, 23, B.lantern('north'), 3)
    for x, z in [(17, 41), (30, 42), (40, 30), (7, 30)]:
        t.fill(x, G + 1, z, x, G + 4, z, 'acacia_fence')
        t.put(x, G + 5, z, 'skeleton_skull|rotation=' + str(t.r.randrange(16)))
    for x in range(18, 30):
        t.put(x, G + 1, 11, prop('hunting_spoils', 'south') if x % 3 == 0 else 'air')
    t.put(23, G + 1, 10, n('druids_cauldron'))
    t.put(21, G + 1, 10, prop('hide_drum', 'south')); t.put(25, G + 1, 10, prop('hide_drum', 'south'))
    rubble(t, 8, G + 1, 18, 2, ['bone_block', 'bone_block|axis=x', 'skeleton_skull|rotation=3', 'coarse_dirt'])
    scatter(t, 0, 0, 47, 47, G, ['dead_bush', 'short_dry_grass', 'tall_dry_grass', 'dead_bush'], .08, on=('red_sand', 'coarse_dirt', 'packed_mud'))
    for x, z in [(3, 25), (44, 6), (44, 42)]:
        tree2(t, x, G + 1, z, 6, 'acacia_log', 'acacia', 2.6)
    import camp_sites as CS            # lookouts, cook-fire cauldrons, hide racks, the warlord's hidden cache (round 8)
    CS.bloodmaw(t, globals())
    return t


def thornhide_grove():
    Th = L['thornhide']
    t = T('thornhide_grove', 45, 50, 45, 0, 81)
    cx = cz = 22
    for x in range(45):
        for z in range(45):
            r = t.r.random()
            t.put(x, 0, z, 'moss_block' if r < .3 else 'podzol' if r < .45 else 'grass_block')
            if r > .8:
                t.put(x, 1, z, t.r.choice(['fern', 'short_grass', 'sweet_berry_bush|age=3', 'moss_carpet', 'lily_of_the_valley']))
    # outer ring of thornhide standing stones with moss
    for i in range(12):
        a = i * math.pi / 6
        x, z = cx + round(math.cos(a) * 19), cz + round(math.sin(a) * 19)
        h = 3 + i % 3
        t.fill(x, 1, z, x, h, z, Th.bricks if i % 2 else 'mossy_cobblestone')
        t.put(x, h + 1, z, Th.lantern('north'))
    t.ring(cx, 0, cz, 17.5, 'mossy_stone_bricks', 1)
    # root flares
    LOG = 'dark_oak_log'
    for i in range(9):
        a = i * 2 * math.pi / 9 + .2
        for s in range(5, 15):
            x, z = cx + round(math.cos(a) * s), cz + round(math.sin(a) * s)
            y = max(0, 4 - (s - 5) // 2)
            t.fill(x, 0, z, x, y, z, 'dark_oak_wood')
            if s > 11:
                t.put(x, y + 1, z, 'moss_carpet')
    # hollow trunk
    TOP = 28
    for y in range(1, TOP):
        r = 6.2 - y * .05
        t.ring(cx, y, cz, r, 'dark_oak_wood' if y < 4 else LOG, 1.6)
        t.disk(cx, y, cz, r - 1.6, 'air')
    # bark detail: moss and vines
    for i in range(160):
        a = t.r.random() * math.pi * 2
        y = t.r.randrange(1, TOP)
        r = 6.3 - y * .05
        x, z = cx + round(math.cos(a) * r), cz + round(math.sin(a) * r)
        if t.at(x, y, z) is None:
            t.put(x, y, z, 'moss_block' if t.r.random() < .5 else 'glow_lichen|' + ('north=true' if math.sin(a) > 0 else 'south=true'))
    t.disk(cx, 0, cz, 4.6, Th.bricks)
    t.ring(cx, 0, cz, 2.6, 'moss_block', 1)
    # shrine entrance (south): arched opening
    for dx in (-1, 0, 1):
        for y in range(1, 5 if dx == 0 else 4):
            for dz in range(3, 8):
                t.put(cx + dx, y, cz + dz, 'air')
    t.put(cx - 2, 4, cz + 6, Th.lantern('south')); t.put(cx + 2, 4, cz + 6, Th.lantern('south'))
    t.put(cx - 1, 4, cz + 6, Th.banner('south')) if False else None
    t.altar(cx, 0, cz - 1, Th.bricks, None, 'green', None, 'moss_carpet')
    for dx, dz in [(-4, -3), (4, -3), (-4, 2), (4, 2)]:
        t.put(cx + dx, 3, cz + dz, Th.lantern('north'))
    t.chest(cx - 3, 1, cz + 3, 'thornhide_grove', 'east')
    # spiral stair inside the trunk to the canopy hall
    import camp_sites as CS            # a real spiral: cells ordered by angle, every step a neighbour of the last (round 8)
    CS.trunk_stair(t, cx, cz, TOP)
    for y in (10, 19):
        t.disk(cx, y, cz, 1.8, 'dark_oak_planks')
        t.put(cx, y + 1, cz, ['lectern|facing=south', 'composter'][y // 19])
        t.chandelier(cx, y + 7, cz, Th.lantern('north'), 1)
    for y in range(5, TOP - 2, 5):
        for a in (0, 2.1, 4.2):
            x, z = cx + round(math.cos(a + y) * 5.4), cz + round(math.sin(a + y) * 5.4)
            t.put(x, y, z, Th.pane)
    # canopy platform and branches
    P = TOP
    t.disk(cx, P, cz, 9.5, 'dark_oak_planks')
    t.ring(cx, P + 1, cz, 9.5, 'dark_oak_fence', 1)
    for i in range(8):
        a = i * math.pi / 4
        for s in range(2, 15):
            x, z = cx + round(math.cos(a) * s), cz + round(math.sin(a) * s)
            y = P - 2 + s // 3 if s > 9 else P - 1
            if s <= 5:
                continue                                    # the stair comes up through the middle: no branch over it
            t.put(x, y, z, LOG + ('|axis=x' if abs(math.cos(a)) > .7 else '|axis=z' if abs(math.sin(a)) > .7 else '|axis=y'))
    for i in range(6):
        a = i * math.pi / 3 + .5
        x, z = cx + round(math.cos(a) * 8), cz + round(math.sin(a) * 8)
        t.put(x, P + 1, z, Th.lantern('north'))
    CS.trunk_exit(t, TOP)
    t.put(cx + 5, P + 1, cz, n('log_bench') + '|facing=west')
    t.put(cx - 5, P + 1, cz, n('log_bench') + '|facing=east')
    t.put(cx, P + 1, cz - 5, n('bone_totem') + '|facing=south')
    # leaf crown
    for x in range(cx - 16, cx + 17):
        for z in range(cz - 16, cz + 17):
            for y in range(P + 3, P + 17):
                d = math.sqrt(((x - cx) / 15.5) ** 2 + ((z - cz) / 15.5) ** 2 + ((y - P - 8) / 7.5) ** 2)
                if d < 1 and (d > .72 or t.r.random() < .05) and t.r.random() < .93:
                    t.soft(x, y, z, leaves(t.r.choice(['dark_oak', 'oak', 'azalea', 'flowering_azalea'])))
    for y in range(TOP, P + 9):
        t.disk(cx, y, cz, 2.2 if y > TOP + 2 else 0, LOG)
    t.fill(cx, P + 1, cz, cx, P + 10, cz, LOG)
    # hanging lanterns and vines from the crown
    for i in range(14):
        a = t.r.random() * math.pi * 2
        s = t.r.uniform(10, 14)
        x, z = cx + round(math.cos(a) * s), cz + round(math.sin(a) * s)
        L_ = t.r.randrange(2, 6)
        for k in range(L_):
            t.soft(x, P + 4 - k, z, ('cave_vines_plant|berries=' + ('true' if k % 2 else 'false')) if k < L_ - 1 else 'cave_vines|age=25,berries=true')
    # druid circle props
    for x, z in [(8, 10), (36, 10), (8, 34), (36, 34)]:
        t.put(x, 1, z, n('bone_totem') + '|facing=south')
        t.put(x + 1, 1, z, 'mossy_cobblestone_wall')
        t.put(x + 1, 2, z, Th.lantern('north'))
    t.post(22, 1, 38, 'fang')
    # ---- detail pass: druid stations, standing-stone lintels, mossy bark, undergrowth
    s_ = t
    t.put(cx + 3, 1, cz - 3, n('druids_cauldron'))
    t.put(cx - 3, 1, cz - 3, n('alchemists_bench'))
    for y in (11, 20):
        t.put(cx + 1, y, cz + 1, n('druids_cauldron') if y == 11 else n('garlic_braid'))
    overgrow(t, (0, 1, 0, 44, TOP + 2, 44), .08, 'vine', 4)
    for i in range(12):
        a = i * math.pi / 6
        x, z = cx + round(math.cos(a) * 19), cz + round(math.sin(a) * 19)
        bush(t, x + round(math.cos(a) * 2), 1, z + round(math.sin(a) * 2), t.r.choice(['azalea', 'flowering_azalea', 'oak']), 1.2)
    scatter(t, 0, 0, 44, 44, 0, ['fern', 'large_fern|upper', 'short_grass', 'moss_carpet', 'brown_mushroom', 'lily_of_the_valley', 'sweet_berry_bush|age=3'], .18,
            on=('grass_block', 'moss_block', 'podzol'))
    for x, z in [(4, 4), (40, 6), (5, 40), (39, 39)]:
        tree2(t, x, 1, z, 9, 'oak_log', 'oak', 3)
    return t


def dawn_chapel():
    Dn = L['dawn']
    G = 10
    t = T('dawn_chapel', 45, 76, 50, G, 91)
    t.terrain('grass_block', 'dirt', 'stone', 16)
    WALL = Dn.bricks
    AM = n('amber_masonry')
    t.trim = AM
    t.jamb = AM
    t.mull = n('amber_masonry_wall')
    DB = n('dawn_brick')
    PW = 'end_stone_brick_wall'
    CU, CUM = 'oxidized_cut_copper', [('oxidized_cut_copper', 9), ('weathered_cut_copper', 2)]
    DMIX = [(WALL, 64), ('end_stone_bricks', 6), ('smooth_sandstone', 5), ('calcite', 4), ('cut_sandstone', 3)]
    # ---- courtyard paving and fortified wall
    for x in range(2, 43):
        for z in range(2, 48):
            if t.r.random() < .35:
                t.put(x, G, z, t.r.choice(['coarse_dirt', 'podzol', 'rooted_dirt']))
    for x in range(1, 44):
        for z in range(1, 49):
            if x in (1, 43) or z in (1, 48):
                t.fill(x, G + 1, z, x, G + 4, z, 'stone_bricks')
                t.put(x, G + 5, z, slab('stone_brick') if (x + z) % 2 else 'stone_bricks')
    retex(t, (0, G + 1, 0, 44, G + 6, 49), 'stone_bricks', 'stone', moss='mossy', ground=G + 1)
    for x, z in [(1, 1), (43, 1), (1, 48), (43, 48)]:
        t.cyl(x, G + 1, z, G + 8, 2.2, 'stone_bricks', 1.2)
        t.ring(x, G + 9, z, 2.6, 'stone_brick_wall', 1)
        t.cone(x, G + 9, z, 2.4, 5, 'stone_bricks', Dn.lantern('north'))
    # gatehouse
    t.fill(18, G + 1, 47, 26, G + 9, 49, 'stone_bricks')
    t.air(20, G + 1, 47, 24, G + 6, 49)
    for x in (20, 24):
        t.put(x, G + 6, 49, stairs('stone_brick', 'east' if x == 20 else 'west', 'top'))
        t.put(x, G + 6, 47, stairs('stone_brick', 'east' if x == 20 else 'west', 'top'))
    crenel(t, 18, 47, 26, 49, G + 10, 'stone_bricks', 'stone_brick_slab|type=bottom')
    t.put(22, G + 7, 49, Dn.banner('south'))
    t.put(22, G + 7, 50, 'air')
    for x in (19, 25):
        t.put(x, G + 4, 50, Dn.lantern('south')) if False else t.put(x, G + 5, 49, 'stone_bricks')
    t.put(19, G + 1, 50, 'air')
    for x in (18, 26):
        t.put(x, G + 3, 50 - 1, 'stone_bricks')
    retex(t, (18, G + 1, 47, 26, G + 10, 49), 'stone_bricks', 'stone', moss='mossy', ground=G + 1)
    for x in range(20, 25):
        for z in range(44, 50):
            t.put(x, G, z, 'polished_andesite' if x in (20, 24) else n('sun_tiles') if (x + z) % 3 else 'smooth_stone')
    # ---- cathedral: nave x15..29, aisles x10..15 and x29..34, z12..34, apse to the north
    x1, x2, z1, z2 = 15, 29, 12, 34
    NH = 20
    t.fill(10, G, z1, 34, G, z2, 'polished_andesite')
    for z in range(z1 + 1, z2):
        for x in range(16, 29):
            t.put(x, G, z, n('sun_tiles') if (x + z) % 2 else 'smooth_stone')
    t.walls(x1, G + 1, z1, x2, G + NH, z2, WALL)
    t.air(x1 + 1, G + 1, z1 + 1, x2 - 1, G + NH + 12, z2 - 1)
    for ax1, ax2 in ((10, 15), (29, 34)):
        t.walls(ax1, G + 1, z1, ax2, G + 7, z2, WALL)
        t.air(ax1 + 1, G + 1, z1 + 1, ax2 - 1, G + 7, z2 - 1)
    piers = list(range(13, 34, 4))      # 13 17 21 25 29 33
    bays = [p + 2 for p in piers[:-1]]  # 15 19 23 27 31
    # arcade between nave and aisles
    for x in (x1, x2):
        for p in piers[:-1]:
            t.air(x, G + 1, p + 1, x, G + 4, p + 3)
            t.air(x, G + 5, p + 2, x, G + 5, p + 2)
            t.put(x, G + 5, p + 1, stairs(AM, 'north', 'top'))
            t.put(x, G + 5, p + 3, stairs(AM, 'south', 'top'))
            t.put(x, G + 6, p + 2, n('gilded_trim'))
        for p in piers:
            t.fill(x, G + 1, p, x, G + NH - 1, p, 'quartz_pillar')
            t.put(x, G + 1, p, AM)
            for o in (-1, 1):
                t.soft(x + o, G + 1, p, stairs(AM, 'west' if o > 0 else 'east'))
    # aisle lean-to roofs (stairs rising to the nave wall)
    for side, xs in (('west', range(9, 15)), ('east', range(35, 29, -1))):
        for i, x in enumerate(xs):
            y = G + 8 + i
            for z in range(z1 - 1, z2 + 2):
                t.put(x, y, z, stairs(t.r.choices([m for m, _ in CUM], [w for _, w in CUM])[0], 'east' if side == 'west' else 'west'))
                if i:
                    t.fill(x, G + 8, z, x, y - 1, z, WALL)
            if i == 0:
                for z in range(z1 - 1, z2 + 2, 2):
                    t.soft(x, y - 1, z, stairs(DB, 'east' if side == 'west' else 'west', 'top'))
    for x in list(range(9, 15)) + list(range(30, 36)):
        for z in (z1 - 1, z2 + 1):
            if t.at(x, G + 8, z) and t.at(x, G + 7, z) in (None, 'air'):
                pass
    # windows: aisles below, triple clerestory above
    for zw in bays:
        t.lancet('z', 10, zw, G + 2, 4, Dn.pane, 1, n('gilded_trim'), -1)
        t.lancet('z', 34, zw, G + 2, 4, Dn.pane, 1, n('gilded_trim'), 1)
        t.lancet('z', x1, zw, G + 15, 4, Dn.pane, 3, n('gilded_trim'), -1)
        t.lancet('z', x2, zw, G + 15, 4, Dn.pane, 3, n('gilded_trim'), 1)
    # flying buttresses over the aisles onto free piers, stepped buttresses on the aisle walls
    for p in piers:
        for wx, o, ax in ((x1, 'west', 10), (x2, 'east', 34)):
            buttress(t, ax, p, o, G + 1, 7, WALL, DB, 2)
            flyer(t, wx, p, o, G + NH - 2, 9, 12, G + 1, WALL, DB, PW, 'lightning_rod')
            t.put(wx + DIRS[o][0], G + NH, p, AM)
            pinnacle(t, wx + DIRS[o][0], G + NH + 1, p, PW, [n('gilded_trim'), 'lightning_rod'], 1)
    # nave wall courses
    ring_trim(t, x1, z1, x2, z2, G + NH, AM, 'top')
    band(t, x1, z1, x2, z2, G + 14, n('gilded_trim'))
    for ax1, ax2 in ((10, 15), (29, 34)):
        ring_trim(t, ax1, z1, ax2, z2, G + 1, AM, 'bottom')
    retex(t, (0, G + 1, 0, 44, G + 40, 49), WALL, DMIX, moss=[('mossy_stone_bricks', 3), ('mossy_cobblestone', 1)], ground=G + 1)
    # steep nave roof, ridge cresting and a fleche at the crossing
    t.gable(x1, z1, x2, z2, G + NH + 1, 'z', CU, CU, 1, 1, WALL, None, 'iron_bars',
            finial=[PW, n('gilded_trim'), 'lightning_rod'], mix=CUM)
    t.cyl(22, G + NH + 8, 22, G + NH + 11, 1.6, n('gilded_trim'), 1)
    for (x, z) in t.ring_cells(22, 22, 1.6):
        t.put(x, G + NH + 10, z, 'iron_bars')
    t.cone(22, G + NH + 12, 22, 2.2, 9, CU, [n('gilded_trim'), 'lightning_rod'])
    # ---- apse: half-round, radial buttresses with pinnacles, tall windows, half-cone roof
    acx, acz, AR = 22, 12, 7.5
    for y in range(G + 1, G + NH + 1):
        for x in range(acx - 9, acx + 10):
            for z in range(acz - 9, acz + 1):
                d = math.hypot(x - acx, z - acz)
                if AR - 1 < d <= AR + .2:
                    t.put(x, y, z, WALL)
                elif d <= AR - 1 and z < acz:
                    t.put(x, y, z, 'air')
    t.disk(acx, G, acz, AR, 'polished_andesite')
    for i in range(5):
        a = math.pi + (i + .5) * math.pi / 5
        ox, oz = math.cos(a), math.sin(a)
        wx_, wz_ = acx + round(ox * (AR - .2)), acz + round(oz * (AR - .2))
        for y in range(G + 3, G + 13):
            t.put(wx_, y, wz_, Dn.pane)
        t.put(wx_, G + 13, wz_, n('gilded_trim'))
        a2 = math.pi + i * math.pi / 5
        for k, top in ((1, G + NH - 2), (2, G + NH - 6), (3, G + 9)):
            x, z = acx + round(math.cos(a2) * (AR + k)), acz + round(math.sin(a2) * (AR + k))
            if z > acz:
                continue
            t.fill(x, G + 1, z, x, top, z, WALL)
            if k == 1:
                pinnacle(t, x, top + 1, z, PW, [n('gilded_trim'), 'lightning_rod'], 2)
            else:
                t.put(x, top + 1, z, slab(DB))
    for t_ in range(10):
        rad = (AR + 1) * (1 - t_ / 10)
        for x in range(acx - 10, acx + 11):
            for z in range(acz - 10, acz + 1):
                dx, dz = x - acx, z - acz
                d = math.hypot(dx, dz)
                if rad - 1.2 < d <= rad + .01:
                    if abs(abs(dx) - abs(dz)) > 0 and d > .5:
                        f = ('west' if dx > 0 else 'east') if abs(dx) > abs(dz) else ('north' if dz > 0 else 'south')
                        t.put(x, G + NH + 1 + t_, z, stairs(CU, f))
                    else:
                        t.put(x, G + NH + 1 + t_, z, CU)
    t.air(x1 + 1, G + 1, z1, x2 - 1, G + NH - 1, z1)
    for x in range(x1 + 1, x2):
        t.put(x, G + NH, z1, AM)
    # sanctuary: raised choir, the altar of the Order, stalls
    t.fill(16, G + 1, 5, 28, G + 1, 13, n('sun_tiles'))
    t.disk(acx, G + 1, acz, AR - 1, n('sun_tiles'))
    for x in range(16, 29):
        t.put(x, G + 1, 14, stairs(n('sun_tile'), 'north'))
    t.put(22, G + 2, 6, prop('iron_crucifix', 'south'))
    t.put(22, G + 2, 9, prop('sun_lectern', 'south'))
    t.put(20, G + 2, 7, prop('reliquary', 'south')); t.put(24, G + 2, 7, prop('reliquary', 'south'))
    for x in (18, 26):
        t.put(x, G + 2, 9, prop('brass_candlestick', 'south'))
        t.put(x, G + 2, 6, prop('brass_candlestick', 'south'))
    t.chest(17, G + 2, 7, 'dawn_chapel', 'east')
    t.put(22, G + 8, 5, prop('wall_crucifix', 'south'))
    for z in (11, 12, 13):
        t.put(16, G + 2, z, prop('chapel_pew', 'east')); t.put(28, G + 2, z, prop('chapel_pew', 'west'))
    rug(t, 21, 8, 23, 13, G + 2, 'yellow', 'white')
    # nave: pews, aisle runner, chandeliers, banners, crucifixes, fonts
    for z in range(17, 33, 2):
        for x in list(range(16, 21)) + list(range(24, 29)):
            t.put(x, G + 1, z, prop('chapel_pew', 'north'))
    for z in range(15, 34):
        t.put(22, G + 1, z, 'yellow_carpet')
        t.put(21, G + 1, z, 'white_carpet'); t.put(23, G + 1, z, 'white_carpet')
    for z in (16, 22, 28):
        t.chandelier(22, G + NH + 5, z, Dn.lantern('north'), 6)
    for p in piers:
        t.put(x1 + 1, G + 10, p, Dn.banner('east'))
        t.put(x2 - 1, G + 10, p, Dn.banner('west'))
    for zw in bays:
        t.put(11, G + 3, zw - 1, prop('wall_crucifix', 'east')); t.put(33, G + 3, zw - 1, prop('wall_crucifix', 'west'))
        t.put(11, G + 1, zw + 1, prop('brass_candlestick', 'east')); t.put(33, G + 1, zw + 1, prop('brass_candlestick', 'west'))
        t.chandelier(12, G + 7, zw, Dn.lantern('north'), 1); t.chandelier(32, G + 7, zw, Dn.lantern('north'), 1)
    for x in (20, 24):
        t.put(x, G + 1, 33, prop('holy_water_font', 'north'))
    t.put(12, G + 1, 14, n('alchemists_bench')); t.put(13, G + 1, 14, 'brewing_stand')
    t.put(32, G + 1, 14, n('warding_lantern'))
    t.put(12, G + 1, 32, 'lectern|facing=east'); t.put(32, G + 1, 32, 'lectern|facing=west')
    # ---- west front: tower with angle buttresses, recessed portal, rose window, belfry and spire
    tx1, tx2, tz1, tz2 = 15, 29, 34, 44
    TH = 34
    t.walls(tx1, G + 1, tz1, tx2, G + TH, tz2, WALL)
    t.air(tx1 + 1, G + 1, tz1 + 1, tx2 - 1, G + TH, tz2 - 1)
    t.fill(tx1, G, tz1, tx2, G, tz2, 'polished_andesite')
    for x, z, o1, o2 in [(tx1, tz2, 'west', 'south'), (tx2, tz2, 'east', 'south'), (tx1, tz1, 'west', 'north'), (tx2, tz1, 'east', 'north')]:
        for o in (o1, o2):
            if o == 'north':
                continue
            buttress(t, x, z, o, G + 1, TH - 4, WALL, DB, 3)
        pinnacle(t, x, G + TH + 1, z, PW, [n('gilded_trim'), PW, 'lightning_rod'], 3, AM)
    for y in (G + 12, G + 24, G + TH):
        band(t, tx1, tz1, tx2, tz2, y, n('gilded_trim'))
    ring_trim(t, tx1, tz1, tx2, tz2, G + 24, AM, 'top')
    corbel_ring(t, tx1, tz1, tx2, tz2, G + TH - 1, AM)
    crenel(t, tx1 - 1, tz1 - 1, tx2 + 1, tz2 + 1, G + TH + 1, WALL, slab(AM))
    # portal: three receding orders of pointed arches
    for k, (w, top) in enumerate(((4, 9), (3, 8), (2, 7))):
        zz = tz2 + 1 - k
        for x in range(22 - w - 1, 22 + w + 2):
            for y in range(G + 1, G + top + 2):
                if k == 0 and zz > tz2:
                    continue
                if abs(x - 22) <= w and y <= G + top - max(0, abs(x - 22) - (w - 2)):
                    t.put(x, y, zz, 'air')
                elif abs(x - 22) <= w + 1 and y <= G + top + 1:
                    t.put(x, y, zz, AM if k % 2 == 0 else n('gilded_trim') if y == G + top + 1 else WALL)
    t.fill(18, G + 1, tz2 + 1, 18, G + 9, tz2 + 1, AM); t.fill(26, G + 1, tz2 + 1, 26, G + 9, tz2 + 1, AM)
    for x in range(18, 27):
        t.put(x, G + 10, tz2 + 1, stairs(AM, 'north', 'top'))
    t.put(22, G + 11, tz2 + 1, prop('iron_crucifix', 'south'))
    t.door2(21, G + 1, tz2 - 2, 'oak', 'south', 'left'); t.door2(23, G + 1, tz2 - 2, 'oak', 'south', 'right')
    t.put(22, G + 1, tz2 - 2, 'air'); t.put(22, G + 2, tz2 - 2, 'air')
    for x in range(20, 25):
        for y in range(G + 3, G + 7):
            if t.at(x, y, tz2 - 2) == 'air' and (x in (20, 24) or y > G + 4):
                t.put(x, y, tz2 - 2, Dn.pane if y < G + 6 else n('gilded_trim'))
    t.rose('x', tz2, 22, G + 17, 3.6, n('gilded_trim'), lambda d, th: Dn.glass if d > 2.2 else 'yellow_stained_glass', 'glowstone', 8)
    ring_trim(t, 18, tz2, 26, tz2, G + 22, AM, 'top', need_wall=False) if False else None
    for x in (17, 27):
        t.lancet('x', tz2, x, G + 13, 7, Dn.pane, 1, n('gilded_trim'), 1)
    # belfry with louvred triple openings on all sides
    for ax, f, cs in (('x', tz1, (19, 25)), ('x', tz2, (19, 25)), ('z', tx1, (37, 41)), ('z', tx2, (37, 41))):
        for c in cs:
            t.lancet(ax, f, c, G + 26, 6, 'iron_bars', 3, n('gilded_trim'), 0, AM, n('amber_masonry_wall'))
    t.fill(tx1 + 1, G + 25, tz1 + 1, tx2 - 1, G + 25, tz2 - 1, 'oak_planks')
    t.air(17, G + 25, 36, 18, G + 25, 37)
    t.fill(22, G + 30, 39, 22, G + TH - 1, 39, 'iron_chain')
    t.put(22, G + 29, 39, 'bell|attachment=ceiling,facing=north')
    t.fill(tx1 + 1, G + TH, tz1 + 1, tx2 - 1, G + TH, tz2 - 1, WALL)
    # octagonal spire with lucarnes
    t.cone(22, G + TH + 1, 39, 6.2, 24, CU, [n('gilded_trim'), PW, 'lightning_rod'])
    for dx, dz, f in ((0, 6, 'south'), (6, 0, 'east'), (-6, 0, 'west'), (0, -6, 'north')):
        x, z = 22 + dx, 39 + dz
        for y in range(G + TH + 2, G + TH + 5):
            t.put(x, y, z, Dn.pane if y < G + TH + 4 else n('gilded_trim'))
        t.put(x + DIRS[f][0], G + TH + 1, z + DIRS[f][1], stairs(AM, OPP[f], 'top'))
    retex_shapes(t, (0, G + 8, 0, 44, G + 70, 49), CU, CUM)
    # tower inside: stair to the undercroft, font, banners, ropes
    t.put(22, G + 1, 41, prop('holy_water_font', 'south')) if False else t.put(26, G + 1, 42, prop('holy_water_font', 'north'))
    t.put(16, G + 5, 39, Dn.banner('east')); t.put(28, G + 5, 39, Dn.banner('west'))
    # ---- undercroft: the Grandmaster's arena (x10..34, z4..33)
    t.room(10, 0, 4, 34, 9, 33, 'stone_bricks', 'polished_andesite', 'stone_bricks')
    retex(t, (10, 0, 4, 34, 9, 33), 'stone_bricks', 'stone')

    def fl(x, z):
        d = math.hypot(x - 22, z - 17)
        return n('gilded_trim') if int(d) == 3 else n('sun_tiles') if d < 3 else 'smooth_stone' if (x + z) % 2 else AM
    t.arena(11, 6, 33, 28, 0, fl, 'quartz_pillar', 8, cover=4, cap='chiseled_quartz_block')
    for (px, pz) in t.last_pillars:
        for dx, dz, f in [(-1, 0, 'east'), (2, 0, 'west'), (0, -1, 'south'), (1, -1, 'south'), (0, 2, 'north'), (1, 2, 'north'), (-1, 1, 'east'), (2, 1, 'west')]:
            t.soft(px + dx, 1, pz + dz, stairs(AM, f))
            t.soft(px + dx, 8, pz + dz, stairs(AM, f, 'top'))
        t.put(px, 4, pz - 1, Dn.banner('north'))
        t.put(px + 1, 4, pz + 2, Dn.banner('south'))
    for x in range(11, 34):
        for z in range(5, 33):
            if (x - 11) % 5 == 0 or (z - 6) % 5 == 0:
                t.put(x, 9, z, AM)
                t.soft(x, 8, z, 'air')
    for x in range(12, 33, 5):
        for z in range(7, 30, 5):
            t.chandelier(x + 2, 9, z + 2, Dn.lantern('north'), 2)
    t.altar(22, 1, 8, n('sun_tiles'), n('sun_tile'), 'yellow', 'stone_brick_wall')
    t.chest(13, 1, 5, 'dawn_undercroft', 'south'); t.chest(31, 1, 5, 'dawn_undercroft', 'south')
    t.put(22, 4, 5, Dn.banner('south'))
    for x in (17, 27):
        brazier(t, x, 1, 5, 'chiseled_stone_bricks')
    for x, z in [(11, 31), (33, 31), (11, 6), (33, 6)]:
        t.put(x, 1, z, prop('iron_crucifix', 'south' if z < 20 else 'north'))
    for z in range(8, 31, 4):
        t.put(11, 2, z, n('warding_lantern')) if z % 8 == 0 else t.put(33, 2, z, n('warding_lantern'))
    t.lair(22, 1, 17, 3)
    t.stair_run(19, G, 41, 0, -1, 10, 'stone_brick', 2, 'stone_bricks', True)        # ten steps: the last one stands on the arena side of the wall (round 8)
    t.air(19, 1, 30, 20, 4, 31)
    for z in range(37, 42):
        t.put(21, G + 1, z, 'oak_fence')
    # ---- grounds: cemetery (south-east), herb and wheat garden (south-west), orchard, paths
    t.post(8, G + 1, 40)
    path(t, [(22, 48), (22, 45)], G, 2, [('polished_andesite', 3), ('smooth_stone', 2), (n('sun_tiles'), 2), ('cracked_stone_bricks', 1)])
    path(t, [(22, 46), (36, 46), (40, 30), (40, 6), (22, 3)], G, 0, [('gravel', 5), ('cobblestone', 2), ('mossy_cobblestone', 1)])
    path(t, [(22, 46), (6, 46), (4, 30), (4, 6), (22, 3)], G, 0, [('gravel', 5), ('cobblestone', 2), ('mossy_cobblestone', 1)])
    for x in range(31, 42, 2):
        for z in (37, 40, 43):
            tomb(t, x, G, z, 'south', None, t.r.choice(['stone_brick', 'mossy_stone_brick', 'andesite']), (x + z) % 4 == 0,
                 t.r.choice(['lily_of_the_valley', 'oxeye_daisy', 'white_tulip', 'azure_bluet']))
    for x in range(4, 13):
        for z in range(37, 45):
            if (x + z) % 2 == 0 and z < 41:
                t.put(x, G, z, 'farmland|moisture=7'); t.put(x, G + 1, z, 'wheat|age=7')
            elif z >= 42:
                t.put(x, G, z, 'farmland|moisture=7'); t.put(x, G + 1, z, n('garlic_crop') + '|age=3' if (x % 2) else 'carrots|age=7')
    t.put(8, G, 41, 'water')
    for x, z in [(4, 36), (13, 36), (4, 45), (13, 45)]:
        t.put(x, G + 1, z, 'oak_fence'); t.put(x, G + 2, z, Dn.lantern('north'))
    for x, z in [(4, 4), (40, 3), (4, 47), (12, 3)]:
        tree2(t, x, G + 1, z, 7, 'oak_log', 'oak', 2.6)
    t.walls(36, G, 3, 41, G + 4, 7, 'stone_bricks')
    t.air(37, G + 1, 4, 40, G + 4, 6)
    t.air(38, G + 1, 7, 38, G + 2, 7)
    t.gable(36, 3, 41, 7, G + 5, 'x', 'spruce', 'spruce_planks', 1, 1, 'stone_bricks', None)
    t.put(37, G + 1, 4, n('alchemists_bench')); t.put(40, G + 1, 4, 'barrel|facing=up'); t.put(40, G + 1, 5, 'barrel|facing=up')
    t.put(37, G + 2, 6, n('garlic_braid')) if False else t.put(37, G + 1, 6, prop('weapon_rack', 'east'))
    t.put(38, G + 1, 8, prop('wall_crucifix', 'south')) if False else None
    t.put(34, G + 1, 45, n('bounty_board'))
    scatter(t, 2, 2, 42, 47, G, ['short_grass', 'short_grass', 'fern', 'dandelion', 'oxeye_daisy', 'azure_bluet', 'lily_of_the_valley', 'rose_bush|upper'], .1,
            on=('grass_block', 'podzol', 'coarse_dirt', 'rooted_dirt'))
    for x, z in [(8, 33), (37, 33), (15, 46), (29, 46), (3, 20), (41, 20), (3, 12), (41, 28)]:
        bush(t, x, G + 1, z, t.r.choice(['oak', 'azalea', 'flowering_azalea']), 1.1)
    return t


reg(moonhowl_circle, 'overworld', ['minecraft:plains', 'minecraft:meadow', 'minecraft:sunflower_plains', 'minecraft:snowy_plains'], 'beard_box', 34, 12, 30310006,
    cuts=(2, 9))
reg(bloodmaw_camp, 'overworld', ['#minecraft:is_badlands', '#minecraft:is_savanna'], 'none', 40, 16, 30310007, cuts=(4, 9, 14))
reg(thornhide_grove, 'overworld', ['minecraft:old_growth_pine_taiga', 'minecraft:old_growth_spruce_taiga', '#minecraft:is_jungle', 'minecraft:forest', 'minecraft:flower_forest'],
    'beard_box', 36, 12, 30310008, cuts=(4, 20, 30))
reg(dawn_chapel, 'overworld', ['minecraft:plains', 'minecraft:meadow', 'minecraft:sunflower_plains', 'minecraft:forest'], 'none', 44, 18, 30310009,
    cuts=(5, 14, 26))


def gunwarden_watchtower():
    Gw = L['gunwarden']
    t = T('gunwarden_watchtower', 33, 50, 33, 0, 101)
    for x in range(33):
        for z in range(33):
            t.put(x, 0, z, 'grass_block' if t.r.random() < .6 else 'coarse_dirt' if t.r.random() < .5 else 'gravel')
    # yard wall with a gate
    for x in range(2, 31):
        for z in range(2, 31):
            if x in (2, 30) or z in (2, 30):
                t.fill(x, 1, z, x, 2, z, 'stone_bricks' if (x + z) % 5 else 'mossy_stone_bricks')
                t.put(x, 3, z, 'stone_brick_wall' if (x + z) % 2 else slab('stone_brick'))
    t.air(14, 1, 30, 18, 3, 30)
    for x in (13, 19):
        t.fill(x, 1, 30, x, 4, 30, Gw.bricks)
        t.put(x, 5, 30, Gw.lantern('south'))
    for z in range(17, 33):
        for x in (15, 16, 17):
            t.put(x, 0, z, 'gravel' if x != 16 else 'stone_bricks')
    # tower x10..22 z8..20 (13 wide), battered base
    x1, z1, x2, z2 = 10, 6, 22, 18
    H = 34
    t.fill(x1 - 1, 0, z1 - 1, x2 + 1, 0, z2 + 1, 'stone_bricks')
    t.walls(x1 - 1, 1, z1 - 1, x2 + 1, 3, z2 + 1, 'stone_bricks')
    t.walls(x1, 1, z1, x2, H, z2, Gw.bricks)
    t.air(x1 + 1, 1, z1 + 1, x2 - 1, H + 3, z2 - 1)
    t.air(x1, 1, z1, x2, 3, z2) if False else None
    t.air(x1 + 1, 1, z1 + 1, x2 - 1, 3, z2 - 1)
    for x, z in [(x1, z1), (x2, z1), (x1, z2), (x2, z2)]:
        for y in range(1, H + 1):
            t.put(x, y, z, 'stone_bricks' if y % 4 < 2 else 'polished_andesite')
    for y in (9, 17, 25):
        t.walls(x1, y, z1, x2, y, z2, 'polished_andesite')
    # arrow slits
    for y in range(5, H - 2, 4):
        for u in (x1 + 3, x1 + 6, x1 + 9):
            t.put(u, y, z1, 'iron_bars'); t.put(u, y + 1, z1, 'iron_bars')
            t.put(u, y, z2, 'iron_bars'); t.put(u, y + 1, z2, 'iron_bars')
        for u in (z1 + 3, z1 + 6, z1 + 9):
            t.put(x1, y, u, 'iron_bars'); t.put(x1, y + 1, u, 'iron_bars')
            t.put(x2, y, u, 'iron_bars'); t.put(x2, y + 1, u, 'iron_bars')
    # door (south)
    t.air(15, 1, z2 - 1, 17, 4, z2 + 1)
    t.door2(16, 1, z2, 'spruce', 'south')
    t.put(15, 1, z2, Gw.bricks); t.put(17, 1, z2, Gw.bricks)
    t.put(15, 2, z2, Gw.bricks); t.put(17, 2, z2, Gw.bricks)
    t.put(16, 3, z2, 'chiseled_stone_bricks')
    t.put(16, 5, z2 + 1, Gw.banner('south'))
    # floors with stair holes and a switchback along the inner walls
    cells = t.rect_cells(x1 + 1, z1 + 1, x2 - 1, z2 - 1)
    t.spiral(cells, 1, H - 1, 'spruce', 'spruce_planks')
    floors = (9, 17, 25, H)
    for y in floors:
        t.fill(x1 + 2, y, z1 + 2, x2 - 2, y, z2 - 2, 'spruce_planks')
    for (cx_, cz_) in cells:
        pass
    # rooms
    for x in range(x1 + 3, x2 - 2):
        t.put(x, 1, z1 + 2, 'barrel|facing=up')
        t.put(x, 2, z1 + 2, 'barrel|facing=up') if x % 2 else None
    t.chest(x1 + 3, 1, z2 - 2, 'gunwarden_armory', 'north')
    t.put(x1 + 6, 1, z2 - 3, 'smithing_table'); t.put(x1 + 7, 1, z2 - 3, 'anvil|facing=east')
    for x in range(x1 + 3, x2 - 2, 2):
        t.put(x, 10, z1 + 2, prop('weapon_rack', 'south'))
        t.put(x, 11, z2 - 2, prop('weapon_rack', 'north'))
    t.put(16, 10, 12, 'cartography_table'); t.put(15, 10, 12, prop('velvet_chair', 'east'))
    for x in range(x1 + 3, x2 - 3, 3):
        t.put(x, 18, z1 + 2, 'brown_bed|facing=north,part=head'); t.put(x, 18, z1 + 3, 'brown_bed|facing=north,part=foot')
    t.chest(x2 - 3, 18, z2 - 2, 'gunwarden_armory', 'north')
    for y in (9, 17, 25):
        t.chandelier(16, y + 7, 12, Gw.lantern('north'), 1)
        t.put(x1 + 1, y + 3, 12, Gw.banner('east')) if False else None
    # firing galleries (timber hoardings) at two heights
    for gy in (17, 28):
        for x in range(x1 - 2, x2 + 3):                       # the gallery floor stops at the tower wall: filling the inside sealed the stair at every gallery height
            for z in range(z1 - 2, z2 + 3):
                if not (x1 + 1 <= x <= x2 - 1 and z1 + 1 <= z <= z2 - 1):
                    t.put(x, gy - 1, z, 'spruce_planks')
        for x in range(x1 - 2, x2 + 3):
            for z in range(z1 - 2, z2 + 3):
                edge = x in (x1 - 2, x2 + 2) or z in (z1 - 2, z2 + 2)
                if edge:
                    for y in range(gy, gy + 3):
                        k = 'stripped_spruce_log' if (x + z) % 4 == 0 else 'air' if y == gy + 1 and (x + z) % 2 else 'spruce_planks'
                        t.put(x, y, z, k)
                if x1 - 2 <= x <= x2 + 2 and z1 - 2 <= z <= z2 + 2 and not (x1 <= x <= x2 and z1 <= z <= z2):
                    t.put(x, gy + 3, z, slab('spruce'))
        for x in range(x1 - 2, x2 + 3, 3):
            for z in (z1 - 2, z2 + 2):
                t.put(x, gy - 2, z, stairs('spruce', 'south' if z == z1 - 2 else 'north', 'top'))
        for z in range(z1 - 2, z2 + 3, 3):
            for x in (x1 - 2, x2 + 2):
                t.put(x, gy - 2, z, stairs('spruce', 'east' if x == x1 - 2 else 'west', 'top'))
        for u, ax in ((16, 'x'), (12, 'z')):
            pass
        t.air(16, gy, z1, 16, gy + 1, z1)
        t.air(16, gy, z2, 16, gy + 1, z2)
        if gy == 17:                                          # a plank in front of each gallery door, over the stair ring, so the floor reaches the door
            t.put(16, gy, z1 + 1, 'spruce_planks'); t.put(16, gy, z2 - 1, 'spruce_planks')
        t.fill(x1 + 1, gy - 1, z1 + 1, x2 - 1, gy - 1, z1 + 1, 'spruce_planks') if gy == 28 else None
        for x in (x1 - 1, x2 + 1):
            t.put(x, gy, 12, Gw.lantern('north'))
            t.put(x, gy, 9, prop('weapon_rack', 'east' if x < x1 else 'west'))
        t.put(13, gy, z1 - 1, 'barrel|facing=up'); t.put(19, gy, z2 + 1, 'barrel|facing=up')
    # machicolations and crenellated roof
    for x in range(x1 - 1, x2 + 2):
        for z in range(z1 - 1, z2 + 2):
            if x in (x1 - 1, x2 + 1) or z in (z1 - 1, z2 + 1):
                f = 'south' if z == z1 - 1 else 'north' if z == z2 + 1 else 'east' if x == x1 - 1 else 'west'
                t.put(x, H, z, stairs('stone_brick', f, 'top'))
                t.put(x, H + 1, z, Gw.bricks)
                t.put(x, H + 2, z, Gw.bricks if (x + z) % 2 else 'air')
    t.fill(x1, H, z1, x2, H, z2, 'stone_bricks')
    for x, z in t.rect_cells(x1 + 1, z1 + 1, x2 - 1, z2 - 1)[30:33]:           # the hatch over the head of the spiral (it ends at its 33rd cell), not over the unused rest of the loop
        t.put(x, H, z, 'air')
    t.fill(15, H + 1, 11, 17, H + 1, 13, 'chiseled_stone_bricks')
    t.put(16, H + 2, 12, 'magma_block')
    t.put(16, H + 3, 12, 'campfire|lit=true')
    for x, z in [(x1 - 1, z1 - 1), (x2 + 1, z1 - 1), (x1 - 1, z2 + 1), (x2 + 1, z2 + 1)]:
        t.fill(x, H + 1, z, x, H + 3, z, Gw.bricks)
        t.put(x, H + 4, z, Gw.lantern('north'))
    t.fill(x1 + 1, H + 1, z1 + 1, x1 + 1, H + 8, z1 + 1, 'spruce_fence')
    t.put(x1 + 2, H + 7, z1 + 1, Gw.banner('south'))
    t.put(x1 + 2, H + 6, z1 + 1, Gw.banner('south'))
    # yard: targets, armory shed, well
    for x in (5, 8):
        t.put(x, 1, 26, 'hay_block'); t.put(x, 2, 26, 'target')
    for z in range(22, 29, 3):
        t.put(27, 1, z, 'target'); t.put(27, 2, z, 'hay_block')
    t.walls(3, 0, 20, 9, 4, 24, 'spruce_planks')
    t.air(4, 1, 21, 8, 4, 23)
    t.air(6, 1, 20, 6, 2, 20)
    t.gable(3, 20, 9, 24, 5, 'x', 'spruce', 'spruce_planks', 1, 1, 'spruce_planks')
    for x in range(4, 9):
        t.put(x, 1, 24 - 1, prop('weapon_rack', 'north')) if x % 2 == 0 else t.put(x, 1, 23, 'barrel|facing=up')
    t.ring(25, 0, 8, 1.6, 'stone_bricks', 1)
    t.put(25, 0, 8, 'water')
    t.ring(25, 1, 8, 1.6, 'cobblestone_wall', 1)
    for dx, dz in [(-1, -1), (1, 1)]:
        t.fill(25 + dx, 2, 8 + dz, 25 + dx, 3, 8 + dz, 'spruce_fence')
    t.fill(24, 4, 7, 26, 4, 9, 'spruce_slab')
    t.post(16, 1, 25)
    # ---- detail pass: battered stone base, mixed masonry, beacon canopy, yard of the hunters
    t.trim = 'stone_brick'
    retex(t, (0, 1, 0, 32, H + 10, 32), Gw.bricks, [(Gw.bricks, 70), ('polished_blackstone_bricks', 5), ('cracked_polished_blackstone_bricks', 3), ('mud_bricks', 3), ('packed_mud', 2)])
    retex(t, (0, 1, 0, 32, 4, 32), 'stone_bricks', 'stone', moss='mossy', ground=1)
    ring_trim(t, x1 - 1, z1 - 1, x2 + 1, z2 + 1, 4, 'stone_brick', 'top')
    ring_trim(t, x1 - 1, z1 - 1, x2 + 1, z2 + 1, 1, 'stone_brick', 'bottom')
    for y in (9, 25):
        ring_trim(t, x1, z1, x2, z2, y, 'stone_brick', 'top')
    for x, z in [(x1 + 1, z1 + 1), (x2 - 1, z1 + 1), (x1 + 1, z2 - 1), (x2 - 1, z2 - 1)]:
        t.fill(x, H + 1, z, x, H + 4, z, 'spruce_fence')
    t.hip(x1, z1, x2, z2, H + 5, 'spruce', 'spruce_planks', 1, 0)
    t.air(14, H + 5, 10, 18, H + 6, 14)
    t.put(16, H + 4, 12, 'iron_chain'); t.put(16, H + 5, 12, 'iron_chain')
    t.put(16, H + 2, 12, 'air'); t.put(16, H + 3, 12, 'campfire|lit=true')
    t.put(x1 + 2, H + 1, z2 - 1, n('warding_lantern'))
    t.put(x2 - 2, H + 1, z1 + 1, prop('weapon_rack', 'south'))
    # inside: alchemy corner, bounty board by the door, garlic braids in the barracks
    t.put(x2 - 3, 1, z2 - 2, n('alchemists_bench')); t.put(x2 - 4, 1, z2 - 2, 'brewing_stand')
    t.put(x1 + 2, 2, z2 - 1, n('garlic_braid')) if False else None
    t.put(18, 1, 19, n('bounty_board'))
    for x in range(x1 + 2, x2 - 1, 3):
        t.put(x, 21, z1 + 1, n('garlic_braid'))
    shelves(t, 'x', z2 - 1, x1 + 2, x1 + 5, 10, 2, 'north')
    t.put(x1 + 7, 10, z2 - 2, prop('velvet_chair', 'north')) if False else None
    # yard: a fenced range, haystacks, a cart, warding lanterns at the gate
    for x in (13, 19):
        t.put(x, 6, 30, n('warding_lantern'))
    for x, z in [(4, 12), (5, 12), (4, 13)]:
        t.put(x, 1, z, 'hay_block')
    t.put(5, 2, 12, 'hay_block')
    for z in range(20, 30):
        t.put(25, 1, z, 'spruce_fence') if z % 3 else t.put(25, 1, z, 'stripped_spruce_log')
    t.put(28, 1, 14, 'spruce_trapdoor|facing=north,half=bottom,open=false'); t.put(29, 1, 14, 'spruce_trapdoor|facing=north,half=bottom,open=false')
    t.put(28, 1, 15, 'barrel|facing=east'); t.put(29, 1, 15, 'barrel|facing=east')
    path(t, [(16, 32), (16, 20)], 0, 1, [('gravel', 4), ('cobblestone', 2), ('coarse_dirt', 1)])
    scatter(t, 0, 0, 32, 32, 0, ['short_grass', 'short_grass', 'dandelion', 'poppy', 'fern'], .1, on=('grass_block',))
    for x, z in [(29, 4), (4, 4), (4, 29), (29, 29)]:
        tree2(t, x, 1, z, 6, 'birch_log' if x < 10 else 'oak_log', 'birch' if x < 10 else 'oak', 2.4)
    overgrow(t, (0, 1, 0, 32, 10, 32), .05, 'vine', 2)
    return t


def arcanum_observatory():
    Ar = L['arcanum']
    t = T('arcanum_observatory', 41, 40, 41, 0, 111)
    cx, cz = 22, 20
    for x in range(41):
        for z in range(41):
            t.put(x, 0, z, 'grass_block' if t.r.random() < .8 else 'moss_block')
            if t.r.random() < .08:
                t.put(x, 1, z, t.r.choice(['short_grass', 'cornflower', 'allium']))
    R = 9
    H = 13
    t.disk(cx, 0, cz, R + 2, 'smooth_stone')
    t.disk(cx, 0, cz, R, 'polished_andesite')
    t.cyl(cx, 1, cz, H, R, Ar.bricks, 1.2)
    for y in range(1, H + 1):
        t.disk(cx, y, cz, R - 1.2, 'air')
    t.ring(cx, 1, cz, R + .6, 'cut_copper', 1)
    t.ring(cx, H, cz, R + .6, 'oxidized_cut_copper', 1)
    t.ring(cx, H + 1, cz, R + .6, slab('oxidized_cut_copper'), 1)
    # floor mosaic: compass rose
    for x in range(cx - R, cx + R + 1):
        for z in range(cz - R, cz + R + 1):
            d = math.hypot(x - cx, z - cz)
            if d < R - 1:
                a = math.atan2(z - cz, x - cx)
                k = 'polished_diorite' if (int(d) % 3) else 'cut_copper'
                if abs(math.sin(2 * a)) < .15:
                    k = 'gold_block' if d < 3 else 'waxed_copper_block'
                t.put(x, 0, z, k)
    # tall windows
    for i in range(10):
        a = i * math.pi / 5 + .1
        x, z = cx + round(math.cos(a) * R), cz + round(math.sin(a) * R)
        for y in range(3, 11):
            t.put(x, y, z, Ar.pane)
        t.put(x, 11, z, 'oxidized_cut_copper')
    # bookshelf ring and gallery balcony
    for y in range(1, 6):
        for x in range(cx - R, cx + R + 1):
            for z in range(cz - R, cz + R + 1):
                d = math.hypot(x - cx, z - cz)
                if R - 2.2 < d <= R - 1.2 and t.at(x, y + 2, z) != Ar.pane and t.at(x, 4, z) != Ar.pane:
                    t.put(x, y, z, 'bookshelf' if y < 5 else 'chiseled_bookshelf|facing=north')
    t.ring(cx, 6, cz, R - 1.3, 'spruce_planks', 2.2)
    t.ring(cx, 7, cz, R - 3.3, 'spruce_fence', 1)
    cells = t.ring_cells(cx, cz, R - 2.5)
    t.spiral(cells[: 10], 1, 6, 'spruce', 'spruce_planks')
    # dome of verdigris copper with an observation slot facing north
    def slot(dx, y, dz):
        if abs(dx) <= 1 and dz < 0:
            return 'air'
        if (dx + dz) % 4 == 0 and y < R - 2:
            return Ar.glass
        return None
    t.dome(cx, H + 1, cz, R + .5, 'oxidized_copper', R, glass=slot, rib='oxidized_cut_copper')
    t.put(cx, H + R + 2, cz, 'lightning_rod')
    # the great telescope on its pier
    t.disk(cx, 1, cz, 2.5, 'polished_deepslate')
    t.disk(cx, 2, cz, 1.5, 'polished_deepslate')
    t.fill(cx, 3, cz, cx, 7, cz, 'copper_block')
    for i in range(16):
        y = 7 + round(i * .75)
        z = cz - round(i * .62)
        for dx in (-1, 0, 1) if i < 12 else (0,):
            t.put(cx + dx, y, z, 'cut_copper' if i % 4 else 'gold_block')
        t.put(cx, y + 1, z, 'cut_copper')
    t.put(cx, 19, cz - 10, 'glass')
    # armillary sphere and sun lectern
    t.put(cx + 4, 1, cz + 3, prop('sun_lectern', 'north'))
    t.put(cx - 4, 1, cz + 3, 'lectern|facing=north')
    t.put(cx + 4, 1, cz - 3, 'enchanting_table')
    for dx, dz in [(-5, -1), (5, -1)]:
        t.put(cx + dx, 1, cz + dz, Ar.lantern('north'))
    t.chandelier(cx, H + R - 1, cz + 4, Ar.lantern('north'), 3)
    t.chest(cx - 6, 1, cz, 'arcanum_observatory', 'east')
    t.put(cx + 3, 7, cz + 5, 'brewing_stand'); t.put(cx - 3, 7, cz + 5, 'cartography_table')
    # entrance portico (south)
    t.air(cx - 1, 1, cz + R - 2, cx + 1, 4, cz + R + 1)
    for dx in (-3, 3):
        t.pillar(cx + dx, cz + R + 2, 1, 5, 'quartz_pillar', 'oxidized_cut_copper', 'oxidized_cut_copper')
    t.fill(cx - 4, 6, cz + R, cx + 4, 6, cz + R + 3, slab('oxidized_cut_copper'))
    t.put(cx, 5, cz + R + 1, Ar.banner('south'))
    for z in range(cz + R + 1, 41):
        for x in (cx - 1, cx, cx + 1):
            t.put(x, 0, z, 'polished_andesite' if x != cx else 'cut_copper')
    # library wing (west)
    wx1, wz1, wx2, wz2 = 2, 14, 12, 26
    t.fill(wx1, 0, wz1, wx2, 0, wz2, 'spruce_planks')
    t.walls(wx1, 1, wz1, wx2, 7, wz2, Ar.bricks)
    t.air(wx1 + 1, 1, wz1 + 1, wx2 + 2, 7, wz2 - 1)
    for z in range(wz1 + 2, wz2 - 1, 3):
        t.lancet('z', wx1, z, 2, 4, Ar.pane, 1, 'oxidized_cut_copper', -1)
    for x in (5, 9):
        t.lancet('x', wz1, x, 2, 4, Ar.pane, 1, 'oxidized_cut_copper', -1)
        t.lancet('x', wz2, x, 2, 4, Ar.pane, 1, 'oxidized_cut_copper', 1)
    t.gable(wx1, wz1, wx2, wz2, 8, 'x', 'oxidized_cut_copper', 'oxidized_cut_copper', 1, 1, Ar.bricks, Ar.pane)
    for x in range(wx1 + 1, wx2 + 1):
        if x % 2:
            for z in (wz1 + 2, wz2 - 2):
                pass
    for z in range(wz1 + 2, wz2 - 1, 2):
        t.fill(4, 1, z, 9, 3, z, 'bookshelf') if z % 4 == 0 else None
    t.put(10, 1, 20, prop('sun_lectern', 'west'))
    t.chandelier(7, 12, 20, Ar.lantern('north'), 2)
    # east alchemy turret with spiral and weather vane
    ex, ez = 35, 13
    t.cyl(ex, 1, ez, 20, 3.3, Ar.bricks, 1.2)
    for y in range(1, 21):
        t.disk(ex, y, ez, 2.1, 'air')
    t.disk(ex, 0, ez, 2.5, 'cut_copper')
    t.spiral(t.ring_cells(ex, ez, 2), 1, 19, 'spruce', 'spruce_planks')
    t.put(ex, 1, ez, 'brewing_stand'); t.put(ex, 2, ez, 'air')
    for y in (6, 12, 17):
        t.put(ex + 3, y, ez, Ar.pane); t.put(ex - 3, y, ez, Ar.pane); t.put(ex, y, ez - 3, Ar.pane)
    t.ring(ex, 21, ez, 4, 'oxidized_cut_copper', 1)
    t.cone(ex, 21, ez, 3.6, 8, 'oxidized_cut_copper', 'lightning_rod')
    t.air(ex - 3, 1, ez, ex - 3, 2, ez)
    # sundial garden
    t.disk(9, 0, 33, 3.5, 'smooth_stone')
    t.put(9, 1, 33, 'chiseled_quartz_block'); t.put(9, 2, 33, 'lightning_rod')
    for i in range(12):
        a = i * math.pi / 6
        t.put(9 + round(math.cos(a) * 3), 1, 33 + round(math.sin(a) * 3), 'cut_copper_slab|type=bottom')
    t.post(30, 1, 33)
    # ---- detail pass: ribbed drum with buttress fins, cornice, instruments, a formal garden
    t.trim = 'oxidized_cut_copper'
    retex(t, (0, 1, 0, 40, 30, 40), Ar.bricks, [(Ar.bricks, 70), ('calcite', 5), ('polished_diorite', 4), ('diorite', 3)],
          moss=[('mossy_stone_bricks', 2)], ground=1)
    for i in range(10):
        a = i * math.pi / 5 + .1 + math.pi / 10
        for k, top in ((1, H), (2, 7)):
            x, z = cx + round(math.cos(a) * (R + k)), cz + round(math.sin(a) * (R + k))
            if t.at(x, 1, z) not in (None, 'air') and t.at(x, 1, z) != 'polished_andesite':
                continue
            t.fill(x, 1, z, x, top, z, 'quartz_pillar')
            t.put(x, top + 1, z, 'oxidized_cut_copper' if k == 1 else 'oxidized_cut_copper_slab|type=bottom')
    for (x, z) in t.ring_cells(cx, cz, R + 1):
        dx, dz = x - cx, z - cz
        f = ('west' if dx > 0 else 'east') if abs(dx) >= abs(dz) else ('north' if dz > 0 else 'south')
        t.soft(x, H - 1, z, stairs('oxidized_cut_copper', f, 'top'))
    t.put(cx + 5, 1, cz - 4, n('alchemists_bench')); t.put(cx + 6, 1, cz - 3, 'brewing_stand')
    t.put(cx - 5, 1, cz - 4, n('runeforge'))
    t.put(cx - 2, 1, cz + 6, 'decorated_pot|facing=north'); t.put(cx + 2, 1, cz + 6, 'decorated_pot|facing=north')
    shelves(t, 'x', wz1 + 1, 4, 10, 1, 3, 'south')
    t.put(8, 1, 23, prop('velvet_chair', 'north')); t.put(6, 1, 22, 'lectern|facing=east')
    rug(t, 5, 18, 9, 22, 1, 'cyan', 'light_gray')
    # garden: clipped hedges, gravel walks, a fountain, cherry trees
    for x0, z0 in ((24, 33), (33, 30)):
        hedge(t, x0, z0, x0 + 5, z0, 1, 'azalea'); hedge(t, x0, z0 + 5, x0 + 5, z0 + 5, 1, 'azalea')
        for x in range(x0 + 1, x0 + 5):
            for z in range(z0 + 1, z0 + 5):
                t.put(x, 0, z, 'gravel' if (x + z) % 3 else 'moss_block')
                if (x + z) % 3 == 0:
                    t.put(x, 1, z, t.r.choice(['allium', 'cornflower', 'lily_of_the_valley']))
    t.disk(15, 0, 36, 2.5, 'cut_copper')
    t.put(15, 0, 36, 'water'); t.ring(15, 1, 36, 2.2, 'cut_copper_slab|type=bottom', 1)
    t.put(15, 1, 36, 'oxidized_copper_bulb|lit=true') if False else t.put(15, 1, 36, 'lightning_rod')
    for x, z in [(4, 4), (38, 30), (36, 4), (3, 38)]:
        tree2(t, x, 1, z, 6, 'cherry_log', 'cherry', 2.8)
    scatter(t, 0, 0, 40, 40, 0, ['short_grass', 'pink_petals|facing=north,flower_amount=3', 'allium', 'azure_bluet', 'short_grass'], .1, on=('grass_block', 'moss_block'))
    return t


def nightblade_hideout():
    Nb = L['nightblade']
    G = 9
    t = T('nightblade_hideout', 35, 28, 35, G, 121)
    t.terrain('grass_block', 'dirt', 'stone', 14)
    for x in range(35):
        for z in range(35):
            if t.r.random() < .4:
                t.put(x, G, z, t.r.choice(['cobblestone', 'gravel', 'coarse_dirt', 'mossy_cobblestone']))
    for x in range(35):
        for z in (16, 17, 18):
            t.put(x, G, z, 'cobblestone' if t.r.random() < .7 else 'mossy_cobblestone')
    # ---------------- the derelict townhouse ----------------
    hx1, hz1, hx2, hz2 = 9, 3, 23, 13
    t.fill(hx1, G, hz1, hx2, G, hz2, 'dark_oak_planks')
    t.walls(hx1, G + 1, hz1, hx2, G + 10, hz2, 'bricks')
    t.air(hx1 + 1, G + 1, hz1 + 1, hx2 - 1, G + 10, hz2 - 1)
    for y in range(G + 6, G + 11):
        for x in range(hx1, hx2 + 1):
            for z in (hz1, hz2):
                t.put(x, y, z, 'dark_oak_log|axis=y' if x % 4 == 1 else 'stripped_dark_oak_wood' if y in (G + 6, G + 10) else 'white_terracotta')
        for z in range(hz1, hz2 + 1):
            for x in (hx1, hx2):
                t.put(x, y, z, 'dark_oak_log|axis=y' if z % 4 == 3 else 'stripped_dark_oak_wood' if y in (G + 6, G + 10) else 'white_terracotta')
    t.fill(hx1 + 1, G + 5, hz1 + 1, hx2 - 1, G + 5, hz2 - 1, 'dark_oak_planks')
    for x in range(hx1 + 2, hx2 - 1, 3):
        for y in (G + 2, G + 7):
            t.put(x, y, hz2, 'glass_pane' if t.r.random() < .4 else 'air')
            t.put(x, y + 1, hz2, 'glass_pane' if t.r.random() < .4 else 'air')
            t.put(x, y, hz1, Nb.pane); t.put(x, y + 1, hz1, Nb.pane)
    t.air(15, G + 1, hz2, 16, G + 3, hz2)
    t.gable(hx1, hz1, hx2, hz2, G + 11, 'x', 'deepslate_tile', 'deepslate_tiles', 1, 1, 'bricks')
    # collapse the east third of the roof and upper floor
    for x in range(18, hx2 + 2):
        for z in range(hz1 - 1, hz2 + 2):
            for y in range(G + 5, G + 18):
                if t.r.random() < .55 + (x - 18) * .08:
                    k = t.at(x, y, z)
                    if k and k != 'air' and not (y < G + 9 and x in (hx2,) and t.r.random() < .5):
                        t.put(x, y, z, 'air')
    for i in range(18):
        x, z = t.r.randrange(18, hx2), t.r.randrange(hz1 + 1, hz2)
        t.put(x, G + 1, z, t.r.choice(['deepslate_tile_slab|type=bottom', 'dark_oak_slab|type=bottom', 'cobweb', 'bricks']))
    # chimney
    t.fill(10, G + 1, 8, 10, G + 17, 9, 'bricks')
    # rooftop lookout on the intact west roof
    t.fill(10, G + 16, 6, 13, G + 16, 10, 'dark_oak_planks')
    t.walls(10, G + 17, 6, 13, G + 17, 10, 'dark_oak_fence')
    t.put(12, G + 17, 8, prop('weapon_rack', 'east'))
    t.put(11, G + 17, 7, Nb.lantern('south'))
    t.put(12, G + 16, 5, Nb.banner('north'))
    # ground floor: a decoy shop with crates
    for x in range(hx1 + 1, 17):
        t.put(x, G + 1, hz1 + 1, 'barrel|facing=up')
    t.put(12, G + 1, 9, 'crafting_table'); t.put(13, G + 1, 9, 'cobweb')
    t.put(11, G + 6, 5, 'red_bed|facing=north,part=head'); t.put(11, G + 6, 6, 'red_bed|facing=north,part=foot')
    # hidden stair down behind the counter
    t.stair_run(20, G, 11, -1, 0, 9, 'stone_brick', 2, 'stone_bricks', True)
    t.put(21, G + 1, 10, 'barrel|facing=up')
    # ---------------- the sewer den ----------------
    t.room(2, 0, 9, 32, 7, 13, 'stone_bricks', 'stone_bricks', 'stone_bricks')   # cross tunnel
    t.fill(3, 0, 11, 31, 0, 11, 'water')
    t.fill(3, -1, 11, 31, -1, 11, 'stone_bricks')
    for x in range(3, 32, 4):
        t.fill(x, 1, 10, x, 1, 12, 'stone_brick_slab|type=top') if False else None
        t.put(x, 6, 10, 'chiseled_stone_bricks'); t.put(x, 6, 12, 'chiseled_stone_bricks')
    for x in (2, 32):
        t.fill(x, 1, 10, x, 4, 12, 'iron_bars')
    t.room(4, 0, 13, 30, 8, 32, Nb.bricks, 'polished_deepslate', 'deepslate_tiles')
    t.air(15, 1, 13, 19, 4, 13)
    t.fill(4, 0, 11, 30, 0, 11, 'water')
    for x in range(4, 31):
        if x % 3 == 0:
            t.put(x, 1, 11, 'oak_trapdoor|half=top,facing=north,open=false') if False else None
    for x in range(14, 21):
        t.put(x, 0, 11, 'stone_bricks' if x % 2 else 'water')
    # den interior: vaulted ribs, bunks, map table, bounty board, racks, banners
    for z in range(15, 32, 4):
        for x in range(5, 30):
            t.put(x, 7, z, 'polished_deepslate')
    for x in (10, 24):
        for z in range(16, 31, 4):
            t.pillar(x, z, 1, 7, 'polished_blackstone_bricks', None, 'chiseled_polished_blackstone')
    for z in range(16, 31, 3):
        t.put(5, 1, z, 'blue_bed|facing=east,part=head'); t.put(6, 1, z, 'blue_bed|facing=east,part=foot')
        t.put(5, 3, z + 1, Nb.lantern('east')) if z < 30 else None
    t.fill(15, 1, 21, 19, 1, 24, 'dark_oak_planks')
    t.put(17, 2, 22, 'cartography_table'); t.put(16, 2, 23, 'lectern|facing=south')
    for x in (14, 20):
        for z in (22, 23):
            t.put(x, 1, z, prop('velvet_chair', 'east' if x == 14 else 'west'))
    t.chandelier(17, 6, 22, Nb.lantern('north'), 2)
    t.put(17, 2, 31, n('bounty_board'))
    t.put(16, 2, 31, Nb.banner('north')); t.put(18, 2, 31, Nb.banner('north'))
    for z in range(16, 31, 2):
        t.put(29, 2, z, prop('weapon_rack', 'west'))
    t.put(27, 1, 18, 'target'); t.put(27, 2, 18, 'hay_block'); t.put(27, 1, 22, 'target')
    t.chest(28, 1, 30, 'nightblade_hideout', 'west')
    t.chest(6, 1, 31, 'nightblade_hideout', 'east')
    t.put(12, 1, 31, 'brewing_stand'); t.put(13, 1, 31, 'cauldron')
    for x in range(7, 28, 5):
        t.put(x, 4, 14, Nb.banner('south'))
    t.stair_run(20, G, 11, -1, 0, 9, 'stone_brick', 2, 'stone_bricks', True)
    t.post(17, 1, 27)
    # alley crates and a lamp
    for x, z in [(4, 4), (5, 4), (4, 5), (28, 6), (29, 6)]:
        t.put(x, G + 1, z, 'barrel|facing=up' if (x + z) % 2 else 'spruce_planks')
    lamp_post(t, 27, G + 1, 15, 'dark_oak_fence', Nb.lantern('north'), 3)
    lamp_post(t, 7, G + 1, 19, 'dark_oak_fence', Nb.lantern('north'), 3)
    # ---- detail pass: soot-stained brick, cornices, a broken street of ruins, den comforts
    t.trim = 'stone_brick'
    retex(t, (0, G + 1, 0, 34, G + 20, 34), 'bricks', [('bricks', 50), ('mud_bricks', 8), ('cracked_stone_bricks', 4), ('polished_blackstone_bricks', 4), ('granite', 2)],
          moss=[('mossy_cobblestone', 2), ('cobblestone', 2)], ground=G + 1)
    ring_trim(t, hx1, hz1, hx2, hz2, G + 5, 'stone_brick', 'top')
    ring_trim(t, hx1, hz1, hx2, hz2, G + 1, 'stone_brick', 'bottom')
    for x in range(hx1 + 2, hx2 - 1, 3):
        t.soft(x, G + 6, hz2 + 1, 'spruce_trapdoor|facing=south,half=top,open=true') if False else None
    ruin_wall(t, 26, 3, 33, 3, G + 1, 6, 'brick')
    ruin_wall(t, 33, 3, 33, 12, G + 1, 5, 'brick')
    ruin_wall(t, 2, 22, 12, 22, G + 1, 4, 'brick')
    ruin_wall(t, 22, 24, 33, 24, G + 1, 5, 'brick')
    for x, z in [(29, 8), (6, 27), (27, 28)]:
        rubble(t, x, G + 1, z, 2, ['bricks', 'cobblestone', 'brick_slab|type=bottom', 'cobweb', 'dark_oak_slab|type=bottom'])
    overgrow(t, (0, G + 1, 0, 34, G + 20, 34), .06, 'vine', 3)
    scatter(t, 0, 0, 34, 34, G, ['short_grass', 'dead_bush', 'fern', 'brown_mushroom'], .07, on=('grass_block', 'coarse_dirt', 'gravel'))
    for x in range(8, 28, 4):
        t.put(x, 5, 30, n('garlic_braid'))
    t.put(25, 1, 30, n('alchemists_bench')); t.put(24, 1, 30, 'brewing_stand')
    rug(t, 14, 25, 20, 29, 1, 'blue', 'black')
    for z in range(16, 31, 3):
        t.put(7, 1, z, 'chest|facing=west,type=single') if False else t.put(7, 1, z, 'barrel|facing=up')
    t.put(17, 1, 18, prop('weapon_rack', 'south'))
    for x in (10, 24):
        for z in range(16, 31, 4):
            t.put(x + 1, 5, z, Nb.lantern('east'))
    t.put(17, 3, 31, prop('wall_crucifix', 'north')) if False else None
    return t


def witchfinder_pyre():
    Dn = L['dawn']
    t = T('witchfinder_pyre', 45, 30, 45, 0, 131)
    cx = cz = 22
    for x in range(45):
        for z in range(45):
            d = max(abs(x - cx), abs(z - cz))
            if d <= 14:
                k = t.r.choice(['cobblestone', 'cobblestone', 'gravel', 'cobbled_deepslate', 'coarse_dirt', 'tuff'])
            else:
                k = 'grass_block' if t.r.random() < .7 else 'coarse_dirt'
            t.put(x, 0, z, k)
            if d > 14 and t.r.random() < .1:
                t.put(x, 1, z, 'short_grass')
    # scorch marks around the pyre
    t.disk(cx, 0, cz, 6, 'blackstone')
    for i in range(40):
        a, s = t.r.random() * 6.3, t.r.uniform(4, 10)
        t.put(cx + round(math.cos(a) * s), 0, cz + round(math.sin(a) * s), t.r.choice(['coal_block', 'blackstone', 'soul_soil']))
    # the pyre: stepped mound, stakes, chains, soul fire
    t.disk(cx, 1, cz, 3.6, 'coal_block')
    t.disk(cx, 2, cz, 2.4, 'stripped_dark_oak_wood')
    t.ring(cx, 1, cz, 4.2, 'soul_campfire|lit=true', .7)
    for dx, dz in [(0, 0), (-2, 1), (2, 1)]:
        t.fill(cx + dx, 3, cz + dz, cx + dx, 8, cz + dz, 'dark_oak_log')
        t.put(cx + dx, 6, cz + dz - 1, 'iron_chain')
        t.put(cx + dx, 5, cz + dz - 1, 'iron_chain')
    t.put(cx, 9, cz, 'soul_lantern|hanging=false')
    for dx in range(-3, 4):
        t.put(cx + dx, 2, cz + 3, 'dark_oak_log|axis=x') if abs(dx) < 3 else None
    # gallows platform
    t.fill(30, 1, 6, 36, 3, 10, 'dark_oak_planks')
    t.walls(30, 1, 6, 36, 3, 10, 'stripped_dark_oak_log')
    for x in range(31, 36):
        t.put(x, 1, 11, stairs('dark_oak', 'north')) if False else None
    t.stair_run(33, 1, 13, 0, -1, 3, 'dark_oak', 2)
    for x in (31, 35):
        t.fill(x, 4, 8, x, 9, 8, 'dark_oak_log')
    t.fill(31, 10, 8, 35, 10, 8, 'dark_oak_log|axis=x')
    for x in (32, 34):
        t.fill(x, 7, 8, x, 9, 8, 'iron_chain')
    # stocks
    for x in (7, 10):
        t.fill(x, 1, 32, x, 2, 32, 'dark_oak_fence')
        t.put(x, 3, 32, 'dark_oak_slab|type=bottom')
        t.put(x + 1, 2, 32, 'dark_oak_trapdoor|facing=north,half=top,open=false')
    # broken columns (cover for the fight)
    for i in range(8):
        a = i * math.pi / 4 + .39
        x, z = cx + round(math.cos(a) * 10), cz + round(math.sin(a) * 10)
        h = 2 + (i * 7) % 5
        t.fill(x, 1, z, x, h, z, 'cracked_stone_bricks' if i % 2 else 'cobbled_deepslate')
        t.put(x, h + 1, z, 'cobbled_deepslate_wall' if i % 3 else 'soul_lantern|hanging=false')
    # burnt ruins of the town around the square
    def charred(x1, z1, x2, z2, h):
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                if x in (x1, x2) or z in (z1, z2):
                    hh = max(1, h - int(t.r.random() ** 1.5 * h))
                    for y in range(1, hh + 1):
                        t.put(x, y, z, t.r.choice(['cobbled_deepslate', 'blackstone', 'stripped_dark_oak_log', 'coal_block', 'polished_blackstone_bricks', 'cracked_polished_blackstone_bricks']))
                else:
                    t.put(x, 0, z, t.r.choice(['soul_soil', 'coarse_dirt', 'dark_oak_planks']))
                    if t.r.random() < .15:
                        t.put(x, 1, z, t.r.choice(['dark_oak_slab|type=bottom', 'cobweb', 'coal_block']))
    charred(2, 2, 12, 10, 7)
    charred(2, 34, 11, 42, 6)
    charred(33, 32, 42, 42, 8)
    charred(36, 14, 43, 24, 5)
    # the Order's chapel tower, gutted
    t.walls(1, 1, 14, 7, 18, 20, 'stone_bricks')
    t.air(2, 1, 15, 6, 18, 19)
    t.air(4, 1, 20, 4, 3, 20)
    ruin(t, 1, 8, 14, 7, 18, 20, .45)
    t.lancet('x', 20, 4, 6, 4, Dn.pane, 1, 'chiseled_stone_bricks', 0)
    t.put(4, 1, 17, 'bell|attachment=floor,facing=north')
    t.put(2, 1, 15, Dn.lantern('south'))
    t.put(6, 4, 19, Dn.banner('north'))
    t.chest(6, 1, 15, 'witchfinder_pyre', 'west')
    # gibbet cages and the Witchfinder's lectern
    for x, z in [(14, 37), (31, 8)]:
        t.walls(x - 1, 4, z - 1, x + 1, 6, z + 1, 'iron_bars')
        t.fill(x - 1, 7, z - 1, x + 1, 7, z + 1, 'iron_bars')
        t.fill(x, 8, z, x, 10, z, 'iron_chain')
        t.fill(x + 2, 1, z, x + 2, 11, z, 'dark_oak_log')
        t.put(x + 1, 11, z, 'dark_oak_log|axis=x'); t.put(x, 11, z, 'dark_oak_log|axis=x')
        t.put(x, 4, z, 'skeleton_skull|rotation=3')
    t.fill(19, 1, 33, 25, 1, 35, 'polished_blackstone_bricks')
    t.put(22, 2, 34, prop('sun_lectern', 'north'))
    t.put(20, 2, 34, prop('iron_crucifix', 'north')); t.put(24, 2, 34, prop('iron_crucifix', 'north'))
    t.put(22, 2, 35, Dn.banner('north'))
    t.lair(cx, 1, cz + 7, 6)
    # ---- detail pass: charred timber frames, ash drifts, wards, a ring of judgement
    for x1_, z1_, x2_, z2_ in ((2, 2, 12, 10), (2, 34, 11, 42), (33, 32, 42, 42), (36, 14, 43, 24)):
        for x, z in [(x1_, z1_), (x2_, z1_), (x1_, z2_), (x2_, z2_)]:
            h = t.r.randint(4, 8)
            t.fill(x, 1, z, x, h, z, 'stripped_dark_oak_log')
        for x in range(x1_, x2_ + 1):
            if t.r.random() < .5:
                t.put(x, t.r.randint(5, 7), z1_, 'dark_oak_log|axis=x')
        overgrow(t, (x1_, 1, z1_, x2_, 9, z2_), .05, 'vine', 1)
    for i in range(90):
        a, d = t.r.random() * 6.3, t.r.uniform(3, 18)
        x, z = cx + round(math.cos(a) * d), cz + round(math.sin(a) * d)
        if t.at(x, 1, z) in (None, 'air'):
            t.put(x, 1, z, t.r.choice(['gray_carpet' if False else 'snow|layers=1', 'light_gray_carpet', 'gray_carpet']) if d < 12 else 'short_grass')
    for i in range(8):
        a = i * math.pi / 4
        x, z = cx + round(math.cos(a) * 14), cz + round(math.sin(a) * 14)
        t.put(x, 1, z, 'cobbled_deepslate')
        t.put(x, 2, z, n('warding_lantern'))
    for x, z in [(14, 37), (31, 8)]:
        t.put(x, 3, z, n('garlic_braid'))
    t.put(19, 2, 33, prop('iron_crucifix', 'north')); t.put(25, 2, 33, prop('iron_crucifix', 'north'))
    t.put(21, 2, 33, prop('brass_candlestick', 'north')); t.put(23, 2, 33, prop('brass_candlestick', 'north'))
    t.put(4, 1, 19, n('bounty_board'))
    scatter(t, 0, 0, 44, 44, 0, ['short_grass', 'dead_bush', 'short_grass', 'fern'], .06, on=('grass_block', 'coarse_dirt'))
    for x, z in [(3, 28), (41, 4), (43, 43)]:
        tree2(t, x, 1, z, 7, 'dark_oak_log', 'dark_oak', 2.5, True)
    # ---- the ritual pit (east of the square): a low ring wall round a bed of soul soil with a gap to the west, four soul fires on its rim, a caged spawner on a
    # plinth in the middle and the Order's cache behind it, a chest on a stone step against the far wall
    px, pz = 38, 28
    t.disk(px, 0, pz, 3.9, 'soul_soil')
    t.ring(px, 1, pz, 4.3, 'polished_blackstone_bricks', .9)
    t.ring(px, 2, pz, 4.3, 'blackstone_wall', .9)
    t.air(px - 6, 1, pz - 1, px - 3, 3, pz + 1)                     # the way in, from the square
    for i in range(3):
        t.put(px - 6 + i, 0, pz, 'cobbled_deepslate'); t.put(px - 6 + i, 0, pz - 1, 'cobbled_deepslate'); t.put(px - 6 + i, 0, pz + 1, 'cobbled_deepslate')
    for a in range(4):
        ang = a * math.pi / 2 + math.pi / 4
        fx, fz = px + round(math.cos(ang) * 3.3), pz + round(math.sin(ang) * 3.3)
        t.put(fx, 1, fz, 'blackstone'); t.put(fx, 2, fz, 'soul_campfire|lit=true')
    t.put(px, 0, pz, 'polished_blackstone_bricks')
    t.spawner(px, 1, pz, 'skeleton')
    t.walls(px - 1, 1, pz - 1, px + 1, 2, pz + 1, 'iron_bars')
    t.put(px, 2, pz, 'iron_bars')
    t.fill(px + 2, 1, pz - 1, px + 3, 1, pz + 1, 'polished_blackstone_bricks')
    t.chest(px + 2, 2, pz, 'witchfinder_pyre', 'west')
    t.put(px + 2, 2, pz - 1, n('warding_lantern')); t.put(px + 2, 2, pz + 1, n('warding_lantern'))
    # soul fires at the four compass points of the square
    for fx, fz in ((cx - 8, cz), (cx + 8, cz), (cx, cz - 8)):
        t.put(fx, 1, fz, 'blackstone'); t.put(fx, 2, fz, 'soul_campfire|lit=true')
    return t


reg(gunwarden_watchtower, 'overworld', ['minecraft:windswept_hills', 'minecraft:plains', 'minecraft:meadow', 'minecraft:savanna', 'minecraft:stony_shore'],
    'beard_box', 36, 12, 30310010, cuts=(10, 18, 29))
reg(arcanum_observatory, 'overworld', ['minecraft:meadow', 'minecraft:cherry_grove', 'minecraft:windswept_hills', 'minecraft:windswept_forest'],
    'beard_box', 38, 14, 30310011, cuts=(3, 8, 16))
reg(nightblade_hideout, 'overworld', ['minecraft:forest', 'minecraft:birch_forest', 'minecraft:taiga', 'minecraft:plains', 'minecraft:dark_forest'],
    'none', 34, 12, 30310012, cuts=(5, 12, 17))
reg(witchfinder_pyre, 'overworld', ['minecraft:plains', 'minecraft:sunflower_plains', 'minecraft:meadow', 'minecraft:savanna'], 'beard_box', 40, 16, 30310013,
    cuts=(3, 9))


# ================================================================ NETHER
def round_tower(t, cx, cz, y0, y1, r, wall, cap, roof=None, roof_h=8, glow=None, trim=None, slit=None):
    """Round tower: string courses, arrow slits, a corbelled parapet and an optional spire."""
    sb = stair_base(trim or wall) or 'stone_brick'
    t.cyl(cx, y0, cz, y1, r, wall, 1.3)
    for y in range(y0, y1 + 1):
        t.disk(cx, y, cz, r - 1.3, 'air')
    t.disk(cx, y0 - 1, cz, r, wall)
    for y in range(y0 + 4, y1, 6):
        t.disk(cx, y, cz, r - 1.2, wall)
    for y in range(y0 + 7, y1 - 2, 8):
        for (x, z) in t.ring_cells(cx, cz, r + .55):
            dx, dz = x - cx, z - cz
            f = ('west' if dx > 0 else 'east') if abs(dx) >= abs(dz) else ('north' if dz > 0 else 'south')
            t.soft(x, y, z, stairs(sb, f, 'top'))
        if slit:
            for dx, dz in ((round(r - .4), 0), (-round(r - .4), 0), (0, round(r - .4)), (0, -round(r - .4))):
                t.put(cx + dx, y + 2, cz + dz, slit); t.put(cx + dx, y + 3, cz + dz, slit)
    ring = t.ring_cells(cx, cz, r + .6)
    for (x, z) in ring:
        dx, dz = x - cx, z - cz
        f = ('west' if dx > 0 else 'east') if abs(dx) >= abs(dz) else ('north' if dz > 0 else 'south')
        t.soft(x, y1, z, stairs(sb, f, 'top'))
    t.ring(cx, y1 + 1, cz, r + .6, trim or wall, 1.2)
    if roof:
        t.cone(cx, y1 + 2, cz, r + .2, roof_h, roof, glow or 'lightning_rod')
    else:
        for i, (x, z) in enumerate(t.ring_cells(cx, cz, r + .3)):
            if i % 2:
                t.put(x, y1 + 2, z, cap)


def vharn_citadel():
    t = T('vharn_citadel', 64, 52, 64, 0, 201)
    B, PB, BAS = 'blackstone', 'polished_blackstone_bricks', 'polished_basalt'
    # foundation and moat
    t.fill(0, 0, 0, 63, 2, 63, B)
    for x in range(64):
        for z in range(64):
            t.put(x, 2, z, t.r.choice([PB, PB, 'cracked_polished_blackstone_bricks', 'polished_blackstone']))
    for x in range(10, 54):
        for z in range(10, 54):
            if not (13 <= x <= 50 and 13 <= z <= 50):
                t.put(x, 2, z, 'lava')
                t.put(x, 1, z, 'magma_block')
    for x in range(9, 55):
        for z in (9, 54):
            t.put(x, 3, z, 'polished_blackstone_wall'); t.put(z, 3, x, 'polished_blackstone_wall')
    # outer curtain wall and towers
    for x in range(3, 61):
        for z in range(3, 61):
            if x in (3, 4, 59, 60) or z in (3, 4, 59, 60):
                t.fill(x, 3, z, x, 13, z, PB if (x + z) % 7 else 'gilded_blackstone')
                if x in (3, 60) or z in (3, 60):
                    t.put(x, 14, z, PB if (x + z) % 2 else 'air')
                    if (x + z) % 6 == 0 and 6 < x < 58 and 6 < z < 58:
                        t.put(x, 9, z, 'iron_bars'); t.put(x, 10, z, 'iron_bars')
    for x in range(5, 59):
        for z in range(5, 59):
            if x in (5, 58) or z in (5, 58):
                t.put(x, 12, z, slab('polished_blackstone_brick', 'top'))
    for cx, cz in [(4, 4), (59, 4), (4, 59), (59, 59)]:
        round_tower(t, cx, cz, 3, 22, 4.5, PB, 'polished_blackstone_wall', 'blackstone', 9, 'magma_block')
        for y in (8, 14, 20):
            for dx, dz in [(4, 0), (-4, 0), (0, 4), (0, -4)]:
                t.put(cx + dx, y, cz + dz, 'iron_bars')
        t.put(cx, 23, cz, 'soul_campfire|lit=true')
    # gate and bridge (south)
    t.air(28, 3, 59, 35, 10, 60)
    for x in (27, 36):
        t.fill(x, 3, 58, x, 18, 61, BAS)
        t.put(x, 19, 59, 'magma_block'); t.put(x, 20, 59, 'fire')
    t.fill(26, 15, 58, 37, 16, 61, PB)
    for x in range(28, 36):
        t.put(x, 10, 60, 'iron_bars'); t.put(x, 9, 60, 'iron_bars')
    for z in range(46, 64):
        for x in range(28, 36):
            t.put(x, 2, z, PB if x in (28, 35) else 'polished_blackstone')
        if 50 <= z <= 54:
            for x in range(28, 36):
                t.put(x, 1, z, 'air') if False else None
            t.put(27, 3, z, 'polished_blackstone_wall'); t.put(36, 3, z, 'polished_blackstone_wall')
    for z in (50, 54):
        for x in (27, 36):
            t.put(x, 4, z, 'soul_lantern|hanging=false')
    # inner keep / throne hall x16..47 z14..47
    x1, z1, x2, z2 = 16, 14, 47, 47
    H = 22
    t.fill(x1, 2, z1, x2, 2, z2, 'polished_blackstone')
    t.walls(x1, 3, z1, x2, H, z2, PB)
    t.air(x1 + 1, 3, z1 + 1, x2 - 1, H - 1, z2 - 1)
    for x in range(x1, x2 + 1, 4):
        for z in (z1, z2):
            t.fill(x, 3, z, x, H + 2, z, BAS)
            t.put(x, H + 3, z, 'magma_block')
    for z in range(z1, z2 + 1, 4):
        for x in (x1, x2):
            t.fill(x, 3, z, x, H + 2, z, BAS)
            t.put(x, H + 3, z, 'magma_block')
    for x in range(x1 + 2, x2 - 1, 4):
        for z, o in ((z1, -1), (z2, 1)):
            t.lancet('x', z, x, 8, 8, 'orange_stained_glass_pane', 1, 'gilded_blackstone', 0)
    for z in range(z1 + 2, z2 - 1, 4):
        for x in (x1, x2):
            t.lancet('z', x, z, 8, 8, 'orange_stained_glass_pane', 1, 'gilded_blackstone', 0)
    t.fill(x1, H, z1, x2, H, z2, PB)
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            if x in (x1, x2) or z in (z1, z2):
                t.put(x, H + 1, z, PB if (x + z) % 2 else 'air')
    # roof braziers and a central lantern spire
    for cx, cz in [(x1 + 4, z1 + 4), (x2 - 4, z1 + 4), (x1 + 4, z2 - 4), (x2 - 4, z2 - 4)]:
        round_tower(t, cx, cz, H + 1, H + 7, 2.6, PB, 'polished_blackstone_wall', 'blackstone', 6, 'magma_block')
    t.cyl(31, H + 1, 30, H + 6, 4, 'gilded_blackstone', 1)
    t.cone(31, H + 7, 30, 4.5, 12, 'blackstone', 'magma_block')
    # keep gate
    t.air(29, 3, z2, 34, 10, z2)
    t.fill(28, 11, z2, 35, 12, z2, 'gilded_blackstone')
    for x in range(29, 35):
        t.put(x, 10, z2, 'iron_chain')
    # throne-hall arena floor with lava channels
    def fl(x, z):
        d = math.hypot(x - 31.5, z - 30.5)
        if int(d) in (4, 9):
            return 'gilded_blackstone'
        return 'polished_blackstone' if (x // 2 + z // 2) % 2 else 'polished_basalt'
    cx, cz = t.arena(x1 + 4, z1 + 6, x2 - 4, z2 - 4, 2, fl, BAS, 14, cover=4, cap='magma_block')
    for z in range(z1 + 2, z2 - 1):
        for x in (x1 + 2, x2 - 2):
            t.put(x, 2, z, 'lava')
            t.put(x, 1, z, 'magma_block')
            t.put(x, 3, z, 'iron_bars') if z % 2 else None
    for x in range(x1 + 2, x2 - 1, 6):
        for z in range(z1 + 6, z2 - 3, 8):
            t.chandelier(x + 3, H - 1, z, 'shroomlight', 3)
    # throne dais (north) and pact altar
    t.fill(24, 3, z1 + 1, 39, 3, z1 + 5, 'gilded_blackstone')
    t.fill(27, 4, z1 + 1, 36, 4, z1 + 3, PB)
    t.fill(24, 3, z1 + 6, 39, 3, z1 + 6, stairs('polished_blackstone_brick', 'north'))
    t.put(31, 5, z1 + 2, n('velvet_throne') + '|facing=south')
    t.put(32, 5, z1 + 2, n('velvet_throne') + '|facing=south')
    t.fill(29, 5, z1 + 1, 34, 14, z1 + 1, 'gilded_blackstone')
    t.fill(30, 6, z1 + 1, 33, 12, z1 + 1, 'orange_stained_glass')
    for x in (28, 35):
        t.fill(x, 5, z1 + 2, x, 9, z1 + 2, BAS)
        t.put(x, 10, z1 + 2, 'magma_block'); t.put(x, 11, z1 + 2, 'fire')
    t.altar(cx, 2, z2 - 8, 'gilded_blackstone', 'polished_blackstone_brick', 'orange', 'polished_blackstone_wall')
    t.lair(cx, 3, cz, 7)
    # treasure alcoves
    for x in (x1 + 1, x2 - 1):
        t.chest(x, 3, z1 + 3, 'vharn_citadel', 'east' if x < 31 else 'west')
    t.chest(x1 + 1, 3, z2 - 3, 'vharn_citadel', 'east')
    # courtyard: statues of chained captives, braziers
    for x, z in [(8, 20), (8, 40), (55, 20), (55, 40), (20, 8), (43, 8)]:
        t.fill(x, 3, z, x, 5, z, B)
        t.put(x, 6, z, 'wither_skeleton_skull|rotation=0')
        t.put(x + 1, 3, z, 'magma_block'); t.put(x + 1, 4, z, 'fire')
    # ---- detail pass: blackstone mix, machicolations, gatehouse, braziers, banners, lava falls
    Dr = L['draugr']
    t.trim = 'polished_blackstone_brick'
    retex(t, (0, 3, 0, 63, 50, 63), PB, 'black')
    corbel_ring(t, 3, 3, 60, 60, 12, 'polished_blackstone_brick')
    for x1_, z1_, x2_, z2_ in ((x1, z1, x2, z2),):
        ring_trim(t, x1_, z1_, x2_, z2_, H - 1, 'polished_blackstone_brick', 'top')
        ring_trim(t, x1_, z1_, x2_, z2_, 3, 'polished_blackstone_brick', 'bottom')
    for x in (26, 37):
        t.fill(x, 3, 56, x + (1 if x == 26 else -1), 22, 58, PB)
        pinnacle(t, x, 23, 57, 'polished_blackstone_wall', ['magma_block', 'fire'], 2)
        gargoyle(t, x, 18, 59 if False else 55, 'north')
    for x in range(28, 36):
        t.put(x, 18, 58, 'iron_chain') if x % 2 else None
    t.put(31, 17, 61, Dr.banner('south')); t.put(32, 17, 61, Dr.banner('south'))
    for (px, pz) in t.last_pillars:
        for dx, dz, f in [(-1, 0, 'east'), (2, 0, 'west'), (0, -1, 'south'), (1, -1, 'south'), (0, 2, 'north'), (1, 2, 'north'), (-1, 1, 'east'), (2, 1, 'west')]:
            t.soft(px + dx, 3, pz + dz, stairs('polished_blackstone_brick', f))
            t.soft(px + dx, 16, pz + dz, stairs('polished_blackstone_brick', f, 'top'))
        t.put(px, 9, pz - 1, Dr.banner('north')); t.put(px + 1, 9, pz + 2, Dr.banner('south'))
        t.put(px - 1, 3, pz, n('blood_brazier'))
    for x in range(x1 + 3, x2 - 2, 4):
        t.put(x, 3, z1 + 8, n('blood_brazier')) if abs(x - cx) > 3 else None
    for z in range(z1 + 4, z2 - 3, 4):
        t.put(x1 + 1, 10, z, Dr.banner('east')); t.put(x2 - 1, 10, z, Dr.banner('west'))
    for x, z in [(8, 8), (55, 8), (8, 55), (55, 55)]:
        t.put(x, 3, z, 'nether_wart_block'); t.put(x, 4, z, 'crimson_fungus')
    for i, (x, z) in enumerate([(6, 30), (57, 30), (30, 6)]):
        for y in range(3, 13):
            t.put(x, y, z, 'lava' if y == 12 else t.at(x, y, z))
    for x in range(14, 50, 5):
        for z in (11, 52):
            t.put(x, 3, z, 'polished_blackstone_wall'); t.put(x, 4, z, 'soul_lantern|hanging=false')
    overgrow(t, (0, 3, 0, 63, 40, 63), .02, 'weeping_vines', 0) if False else None
    for i in range(40):
        x, z = t.r.randrange(5, 59), t.r.randrange(5, 59)
        y = 13
        if t.at(x, y, z) and t.at(x, y - 1, z) == 'air':
            t.put(x, y - 1, z, 'weeping_vines_plant'); t.put(x, y - 2, z, 'weeping_vines')
    return t


def vesper_blood_shrine():
    V = L['vesper']
    t = T('vesper_blood_shrine', 31, 36, 31, 0, 211)
    cx = cz = 15
    for x in range(31):
        for z in range(31):
            t.put(x, 0, z, 'crimson_nylium' if t.r.random() < .6 else 'netherrack')
            if t.r.random() < .15:
                t.put(x, 1, z, t.r.choice(['crimson_roots', 'crimson_fungus', 'nether_sprouts']))
    t.disk(cx, 0, cz, 11, V.bricks)
    t.disk(cx, 0, cz, 9, 'polished_blackstone_bricks')
    # octagonal chapel
    R = 7
    for y in range(1, 13):
        for x in range(cx - R, cx + R + 1):
            for z in range(cz - R, cz + R + 1):
                d = max(abs(x - cx), abs(z - cz), (abs(x - cx) + abs(z - cz)) * .72)
                if R - 1 < d <= R:
                    k = V.bricks
                    a = math.atan2(z - cz, x - cx)
                    if 3 <= y <= 9 and abs(x - cx) in (0, 1) or 3 <= y <= 9 and abs(z - cz) in (0, 1):
                        k = V.pane
                    if y in (1, 12):
                        k = 'polished_blackstone_bricks'
                    t.put(x, y, z, k)
                elif d <= R - 1:
                    t.put(x, y, z, 'air')
    for y in range(13, 26):
        r = R * (1 - (y - 13) / 13)
        for x in range(cx - R, cx + R + 1):
            for z in range(cz - R, cz + R + 1):
                d = max(abs(x - cx), abs(z - cz), (abs(x - cx) + abs(z - cz)) * .72)
                if r - 1.2 < d <= r:
                    t.put(x, y, z, 'nether_bricks' if y % 3 else V.bricks)
    t.fill(cx, 26, cz, cx, 28, cz, 'iron_bars')
    t.put(cx, 29, cz, V.lantern('north'))
    # door south
    t.air(cx - 1, 1, cz + R - 1, cx + 1, 4, cz + R)
    t.put(cx, 5, cz + R, TRACERY)
    # interior
    t.altar(cx, 0, cz, 'crimson_planks', None, 'red', 'polished_blackstone_wall', 'red_carpet')
    for dx, dz in [(-4, -4), (4, -4), (-4, 4), (4, 4)]:
        t.put(cx + dx, 1, cz + dz, n('blood_basin') + '|blood=4,powered=false')
    for dx, dz in [(0, -5), (-5, 0), (5, 0)]:
        t.put(cx + dx, 1, cz + dz, n('gothic_candelabra') + '|facing=north')
    t.chandelier(cx, 15, cz, n('crimson_chandelier') + '|facing=north', 3)
    t.chest(cx - 5, 1, cz - 3, 'vesper_blood_shrine', 'east')
    t.put(cx, 4, cz - 6, V.banner('south'))
    # pinnacles and blood fountains outside
    for i in range(8):
        a = i * math.pi / 4
        x, z = cx + round(math.cos(a) * 10), cz + round(math.sin(a) * 10)
        t.fill(x, 1, z, x, 4, z, 'polished_blackstone_wall' if i % 2 else V.bricks)
        t.put(x, 5, z, V.lantern('north'))
    for x, z in [(4, 26), (26, 26)]:
        t.put(x, 1, z, n('blood_basin') + '|blood=3,powered=false')
        t.put(x, 2, z, n('bat_gargoyle') + '|facing=south')
    t.post(cx, 1, cz + 10, 'vesper')
    # ---- detail pass: buttress fins with pinnacles, blood press and hemomancy table, huge fungi
    t.trim = 'polished_blackstone_brick'
    retex(t, (0, 1, 0, 30, 30, 30), V.bricks, [(V.bricks, 66), ('nether_bricks', 8), ('cracked_nether_bricks', 4), ('red_nether_bricks', 4)])
    for i in range(8):
        a = i * math.pi / 4 + math.pi / 8
        for k, top in ((1, 13), (2, 8), (3, 4)):
            x, z = cx + round(math.cos(a) * (R + k - .3)), cz + round(math.sin(a) * (R + k - .3))
            if t.at(x, 1, z) in (None, 'air') or k > 1:
                t.fill(x, 1, z, x, top, z, 'polished_blackstone_bricks')
                t.put(x, top + 1, z, 'polished_blackstone_brick_slab|type=bottom' if k > 1 else 'polished_blackstone_wall')
                if k == 1:
                    t.put(x, top + 2, z, V.lantern('north'))
    for y in (1, 12):
        for (x, z) in t.ring_cells(cx, cz, R + .6):
            if t.at(x, y, z) in (None, 'air'):
                dx, dz = x - cx, z - cz
                f = ('west' if dx > 0 else 'east') if abs(dx) >= abs(dz) else ('north' if dz > 0 else 'south')
                t.put(x, y, z, stairs('polished_blackstone_brick', f, 'top' if y > 1 else 'bottom'))
    t.put(cx - 4, 1, cz, n('hemomancy_table')); t.put(cx + 4, 1, cz, n('blood_press'))
    t.put(cx, 1, cz - 5, n('coffin')) if False else t.put(cx + 3, 1, cz - 4, n('coffin'))
    for x, z in [(4, 5), (26, 6), (5, 22), (25, 21)]:
        t.fill(x, 1, z, x, 6, z, 'crimson_stem')
        for dx in range(-2, 3):
            for dz in range(-2, 3):
                if abs(dx) + abs(dz) < 4:
                    t.soft(x + dx, 7, z + dz, 'nether_wart_block')
                    if abs(dx) + abs(dz) < 2:
                        t.soft(x + dx, 8, z + dz, 'nether_wart_block')
                    if abs(dx) == 2 or abs(dz) == 2:
                        t.soft(x + dx, 6, z + dz, 'nether_wart_block' if t.r.random() < .6 else 'weeping_vines')
        t.put(x + 1, 7, z, 'shroomlight')
    return t


def hunters_last_stand():
    Dn, Gw = L['dawn'], L['gunwarden']
    t = T('hunters_last_stand', 35, 20, 35, 0, 221)
    for x in range(35):
        for z in range(35):
            t.put(x, 0, z, t.r.choice(['soul_soil', 'soul_sand', 'basalt|axis=y', 'blackstone', 'soul_soil']))
    # broken star-fort walls of stone and amber masonry
    for x in range(3, 32):
        for z in range(3, 32):
            if x in (3, 31) or z in (3, 31):
                h = 1 + int(t.r.random() ** .7 * 7)
                for y in range(1, h + 1):
                    t.put(x, y, z, t.r.choice(['stone_bricks', 'cracked_stone_bricks', AMBER, Dn.bricks, 'mossy_stone_bricks']))
    for cx, cz in [(3, 3), (31, 3), (3, 31), (31, 31)]:
        t.cyl(cx, 1, cz, 9, 2.4, Dn.bricks, 1.2)
        ruin(t, cx - 3, 3, cz - 3, cx + 3, 9, cz + 3, .5)
    t.air(15, 1, 31, 19, 8, 31)
    # barricades: fences, carts, sandbags (barrels/hay)
    for x in range(8, 27):
        if x % 4:
            t.put(x, 1, 24, 'spruce_fence'); t.put(x, 2, 24, 'spruce_fence' if x % 2 else 'air')
    for x, z in [(10, 23), (11, 23), (22, 23), (23, 23)]:
        t.put(x, 1, z, 'hay_block'); t.put(x, 2, z, 'barrel|facing=up') if x % 2 else None
    # the fallen: bones, weapons, a last campfire, an overturned banner
    for i in range(14):
        x, z = t.r.randrange(6, 29), t.r.randrange(6, 29)
        t.put(x, 1, z, t.r.choice(['bone_block', 'skeleton_skull|rotation=' + str(t.r.randrange(16)), 'bone_block|axis=x']))
    t.disk(17, 0, 15, 2, 'cobblestone')
    t.put(17, 1, 15, 'soul_campfire|lit=true')
    for dx, dz in [(2, 0), (-2, 0), (0, 2)]:
        t.put(17 + dx, 1, 15 + dz, n('log_bench') + '|facing=' + ('west' if dx > 0 else 'east' if dx < 0 else 'north'))
    # command tent and weapon racks
    tent(t, 6, 6, 13, 12, 0, lambda x, z: 'white_wool' if (x + z) % 3 else 'yellow_wool', 'x')
    t.chest(9, 1, 9, 'hunters_last_stand', 'south')
    t.put(11, 1, 9, prop('sun_lectern', 'south'))
    t.put(7, 1, 9, Gw.lantern('east'))
    for z in range(8, 22, 3):
        t.put(29, 1, z, prop('weapon_rack', 'west'))
    t.fill(22, 1, 7, 27, 1, 11, 'polished_andesite')
    t.put(24, 2, 9, prop('iron_crucifix', 'south'))
    t.put(25, 2, 9, Dn.lantern('south')); t.put(23, 2, 9, Dn.lantern('south'))
    t.fill(16, 1, 6, 16, 7, 6, 'spruce_fence')
    t.put(17, 6, 6, Dn.banner('south')); t.put(17, 5, 6, Dn.banner('south'))
    t.chest(27, 1, 27, 'hunters_last_stand', 'west')
    t.post(17, 1, 20)
    # ---- detail pass: a broken palisade, wards, the order's alchemy cart, bones and soul fire
    for x in range(5, 30, 2):
        h = t.r.randint(1, 4)
        t.fill(x, 1, 29, x, h, 29, 'stripped_spruce_log') if t.r.random() < .7 else None
    for x, z in [(8, 20), (26, 20), (8, 28), (26, 28)]:
        t.put(x, 1, z, 'stone_bricks'); t.put(x, 2, z, n('warding_lantern'))
    t.put(20, 1, 9, n('alchemists_bench')); t.put(21, 1, 9, 'barrel|facing=up'); t.put(20, 2, 9, 'air')
    for i in range(20):
        x, z = t.r.randrange(4, 31), t.r.randrange(4, 31)
        if t.at(x, 1, z) in (None, 'air'):
            t.put(x, 1, z, t.r.choice(['soul_fire', 'bone_block|axis=x', 'skeleton_skull|rotation=5', 'cobweb', 'soul_campfire|lit=false']))
    for x, z in [(5, 30), (29, 5), (30, 30)]:
        rubble(t, x, 1, z, 2.2, ['stone_bricks', 'cracked_stone_bricks', 'stone_brick_slab|type=bottom', AMBER, 'cobblestone'])
    t.put(16, 1, 13, n('bounty_board'))
    for z in range(8, 22, 3):
        t.put(30, 2, z, n('garlic_braid')) if t.at(30, 2, z) in (None, 'air') else None
    return t


# ================================================================ END
def islet(t, cx, cz, top, rx, rz, depth, mat='end_stone'):
    for x in range(cx - rx, cx + rx + 1):
        for z in range(cz - rz, cz + rz + 1):
            d = math.hypot((x - cx) / rx, (z - cz) / rz)
            if d < 1:
                dd = int(depth * (1 - d) ** .7 + t.r.random() * 2)
                for y in range(top - dd, top + 1):
                    t.soft(x, y, z, mat if y < top else 'end_stone')


def nyx_sanctum():
    t = T('nyx_sanctum', 56, 64, 64, 0, 301)
    P = 14
    EB, PU, OB = 'end_stone_bricks', 'purpur_block', 'obsidian'
    islet(t, 28, 38, P, 25, 25, 14)
    # void arena: a floating disc at the north joined by a narrow causeway
    acx, acz, AR = 28, 11, 11
    islet(t, acx, acz, P, 12, 10, 8, 'obsidian')
    for x in range(acx - AR - 1, acx + AR + 2):
        for z in range(acz - AR - 1, acz + AR + 2):
            d = math.hypot(x - acx, z - acz)
            if d <= AR:
                k = 'crying_obsidian' if int(d) in (3, 8) else 'obsidian' if (x + z) % 2 else 'purpur_block'
                if d < 1.5:
                    k = 'amethyst_block'
                t.put(x, P, z, k)
                for y in range(P + 1, P + 12):
                    t.put(x, y, z, 'air')
    for i in range(8):
        a = i * math.pi / 4 + math.pi / 8
        x, z = acx + round(math.cos(a) * 9), acz + round(math.sin(a) * 9)
        h = 6 + (i % 3) * 2
        t.fill(x, P + 1, z, x, P + h, z, 'purpur_pillar')
        t.put(x, P + h + 1, z, 'end_rod')
        t.put(x, P + h // 2, z, 'magenta_stained_glass')
    for i in range(4):
        a = i * math.pi / 2
        x, z = acx + round(math.cos(a) * 5), acz + round(math.sin(a) * 5)
        t.put(x, P, z, 'air')
        t.put(x, P - 1, z, 'air')
    t.lair(acx, P + 1, acz, 8)
    for z in range(acz + AR, 25):
        for x in range(26, 31):
            t.put(x, P, z, EB if x in (26, 30) else 'purpur_block')
            t.soft(x, P - 1, z, 'end_stone')
        t.put(26, P + 1, z, 'purpur_slab|type=bottom'); t.put(30, P + 1, z, 'purpur_slab|type=bottom')
    # cathedral x17..39 z24..56
    x1, z1, x2, z2 = 17, 24, 39, 54
    H = 22
    t.fill(x1 - 3, P, z1 - 1, x2 + 3, P, z2 + 8, EB)
    t.walls(x1, P + 1, z1, x2, P + H, z2, PU)
    t.air(x1 + 1, P + 1, z1 + 1, x2 - 1, P + H + 12, z2 - 1)
    for x in range(x1 + 1, x2):
        for z in range(z1 + 1, z2):
            t.put(x, P, z, 'obsidian' if (x + z) % 2 else 'purpur_block')
    for z in range(z1, z2 + 1, 4):
        for x in (x1, x2):
            t.fill(x, P + 1, z, x, P + H + 1, z, 'purpur_pillar')
            o = -1 if x == x1 else 1
            for k in range(1, 5):
                top = P + H - k * 3
                t.fill(x + o * k, P + 1, z, x + o * k, top, z, EB)
                t.put(x + o * k, top + 1, z, stairs('end_stone_brick', 'east' if o < 0 else 'west'))
            t.put(x + o * 4, P + H - 11, z, 'end_rod')
    for z in range(z1 + 2, z2 - 1, 4):
        for x in (x1, x2):
            t.lancet('z', x, z, P + 3, 14, 'purple_stained_glass_pane', 1, 'crying_obsidian', 0)
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            if (x in (x1, x2) or z in (z1, z2)) and t.at(x, P + H, z) == PU:
                t.put(x, P + H, z, EB)
    t.gable(x1, z1, x2, z2, P + H + 1, 'z', 'purpur', 'purpur_block', 1, 1, PU, 'magenta_stained_glass', 'end_rod')
    # opening toward the arena (north) as a great arch
    for dx in range(-4, 5):
        top = P + 10 + (4 - abs(dx))
        t.air(28 + dx, P + 1, z1, 28 + dx, top, z1)
    t.rose('x', z1, 28, P + 18, 3.6, 'crying_obsidian', lambda d, th: 'magenta_stained_glass' if d > 2 else 'purple_stained_glass', 'amethyst_block')
    # twin west towers (south facade) with spires
    for tx in (x1 - 1, x2 + 1):
        t.walls(tx - 4, P + 1, z2, tx + 4, P + 36, z2 + 7, PU)
        t.air(tx - 3, P + 1, z2 + 1, tx + 3, P + 36, z2 + 6)
        for y in range(P + 6, P + 34, 7):
            t.lancet('x', z2 + 7, tx, y, 4, 'purple_stained_glass_pane', 1, 'crying_obsidian', 0)
            t.lancet('z', tx - 4 if tx < 28 else tx + 4, z2 + 3, y, 4, 'purple_stained_glass_pane', 1, 'crying_obsidian', 0)
        for y in (P + 12, P + 24, P + 36):
            t.walls(tx - 4, y, z2, tx + 4, y, z2 + 7, EB)
        t.hip(tx - 4, z2, tx + 4, z2 + 7, P + 37, 'purpur', 'purpur_block', 2, 1)
        t.fill(tx, P + 46, z2 + 3, tx, P + 49, z2 + 3, 'end_rod')
    t.rose('x', z2 + 7, 28, P + 16, 4.5, 'obsidian', lambda d, th: 'purple_stained_glass' if d > 2.5 else 'magenta_stained_glass', 'amethyst_block')
    t.air(26, P + 1, z2, 30, P + 6, z2 + 7)
    t.walls(25, P + 1, z2, 31, P + 9, z2 + 7, PU)
    t.air(26, P + 1, z2, 30, P + 7, z2 + 7)
    t.fill(25, P + 8, z2 + 7, 31, P + 9, z2 + 7, 'crying_obsidian')
    # nave furnishings
    for z in range(z1 + 6, z2 - 2, 2):
        for x in list(range(20, 26)) + list(range(31, 37)):
            t.put(x, P + 1, z, stairs('purpur', 'south'))
    for z in range(z1 + 1, z2):
        t.put(28, P + 1, z, 'purple_carpet')
    for z in range(z1 + 4, z2 - 2, 7):
        t.chandelier(28, P + H + 6, z, 'end_rod', 6)
        t.put(28, P + H - 1, z, 'amethyst_block')
    t.altar(28, P, z1 + 4, 'amethyst_block', 'purpur', 'purple', 'purpur_pillar', 'magenta_carpet')
    t.chest(x1 + 2, P + 1, z1 + 2, 'nyx_sanctum', 'east')
    t.chest(x2 - 2, P + 1, z1 + 2, 'nyx_sanctum', 'west')
    for x, z in [(x1 + 2, z2 - 3), (x2 - 2, z2 - 3)]:
        t.put(x, P + 1, z, 'chorus_flower|age=5')
    # ---- detail pass: purpur mix, pinnacles on every buttress, framed lancets, arena braziers
    Li = L['lilin']
    retex(t, (0, P + 1, 0, 55, 63, 63), PU, 'purpur')
    retex(t, (0, P + 1, 0, 55, 63, 63), EB, [(EB, 60), ('end_stone', 6), ('purpur_block', 3)])
    for z in range(z1, z2 + 1, 4):
        for x in (x1, x2):
            o = -1 if x == x1 else 1
            pinnacle(t, x + o * 4, P + H - 10, z, 'end_stone_brick_wall', ['purpur_block', 'end_rod'], 1)
            t.put(x, P + H + 2, z, 'end_rod')
    ring_trim(t, x1, z1, x2, z2, P + H, 'purpur', 'top')
    for i in range(8):
        a = i * math.pi / 4 + math.pi / 8
        x, z = acx + round(math.cos(a) * 9), acz + round(math.sin(a) * 9)
        for dx, dz, f in [(-1, 0, 'east'), (1, 0, 'west'), (0, -1, 'south'), (0, 1, 'north')]:
            t.soft(x + dx, P + 1, z + dz, stairs('purpur', f))
        t.put(x, P + 4, z + 1, Li.banner('south')) if False else None
    for i in range(12):
        a = i * math.pi / 6
        x, z = acx + round(math.cos(a) * 11), acz + round(math.sin(a) * 10)
        t.put(x, P + 1, z, 'purpur_pillar')
        t.put(x, P + 2, z, 'soul_campfire|lit=true' if i % 2 else 'end_rod')
    for dx in (-2, 2):
        t.put(28 + dx, P + 1, z2 + 6, 'purpur_block'); t.put(28 + dx, P + 2, z2 + 6, 'end_rod')
    
    # floating shards around the islet
    for x, z, y in [(5, 30, P + 6), (50, 40, P + 9), (8, 58, P + 3), (48, 12, P + 12)]:
        t.disk(x, y, z, 2, 'end_stone')
        t.disk(x, y - 1, z, 1, 'end_stone')
        t.put(x, y + 1, z, 'end_rod')
    return t


def void_observatory():
    t = T('void_observatory', 29, 40, 29, 0, 311)
    P = 10
    cx = cz = 14
    islet(t, cx, cz, P, 12, 11, 10)
    t.disk(cx, P, cz, 9, 'end_stone_bricks')
    t.cyl(cx, P + 1, cz, P + 18, 4.5, 'end_stone_bricks', 1.3)
    for y in range(P + 1, P + 19):
        t.disk(cx, y, cz, 3.2, 'air')
    for y in (P + 6, P + 12):
        t.disk(cx, y, cz, 3.2, 'purpur_block')
    t.spiral(t.ring_cells(cx, cz, 2.6), P + 1, P + 17, 'purpur', 'purpur_block')
    t.disk(cx, P + 6, cz, 1.2, 'purpur_block')
    for y in range(P + 3, P + 17, 4):
        for dx, dz in [(4, 0), (-4, 0), (0, 4), (0, -4)]:
            t.put(cx + dx, y, cz + dz, 'purple_stained_glass_pane')
    t.air(cx, P + 1, cz + 3, cx, P + 2, cz + 5)
    # shattered glass dome
    t.dome(cx, P + 19, cz, 5, 'purple_stained_glass', 5, rib='purpur_pillar')
    ruin(t, cx - 6, P + 21, cz - 6, cx + 6, P + 25, cz + 6, .6)
    t.disk(cx, P + 19, cz, 4.5, 'purpur_block')
    for i in range(6):
        t.put(cx + i - 2, P + 20 + i // 2, cz - i // 2, 'end_rod')
    t.put(cx + 1, P + 20, cz + 1, 'lectern|facing=north')
    t.chest(cx - 1, P + 20, cz + 2, 'void_observatory', 'north')
    t.chest(cx + 2, P + 7, cz, 'void_observatory', 'west')
    for i in range(10):
        x, z = t.r.randrange(4, 25), t.r.randrange(4, 25)
        if math.hypot(x - cx, z - cz) > 5:
            t.put(x, P + 1, z, t.r.choice(['end_stone_brick_slab|type=bottom', 'purpur_slab|type=bottom', 'end_rod', 'end_stone_bricks']))
    # ---- detail pass: buttress fins, a corbelled balcony, instruments, chorus garden, drifting shards
    retex(t, (0, P + 1, 0, 28, 39, 28), 'end_stone_bricks', [('end_stone_bricks', 60), ('end_stone', 8), ('purpur_block', 3)])
    for i in range(6):
        a = i * math.pi / 3 + .3
        for k, top in ((1, P + 16), (2, P + 9), (3, P + 4)):
            x, z = cx + round(math.cos(a) * (4.5 + k)), cz + round(math.sin(a) * (4.5 + k))
            t.fill(x, P + 1, z, x, top, z, 'purpur_pillar' if k == 1 else 'end_stone_bricks')
            t.put(x, top + 1, z, 'end_rod' if k == 1 else 'end_stone_brick_slab|type=bottom')
    for (x, z) in t.ring_cells(cx, cz, 5.6):
        dx, dz = x - cx, z - cz
        f = ('west' if dx > 0 else 'east') if abs(dx) >= abs(dz) else ('north' if dz > 0 else 'south')
        t.soft(x, P + 12, z, stairs('purpur', f, 'top'))
        t.soft(x, P + 13, z, 'purpur_slab|type=bottom')
    t.put(cx - 2, P + 7, cz - 1, n('alchemists_bench')); t.put(cx - 2, P + 13, cz + 1, 'lectern|facing=east')
    t.put(cx + 1, P + 13, cz - 2, 'brewing_stand')
    for x, z in [(4, 8), (23, 5), (6, 22), (22, 23)]:
        t.put(x, P + 1, z, 'chorus_plant|up=true,down=true')
        t.put(x, P + 2, z, 'chorus_plant|down=true,up=true'); t.put(x, P + 3, z, 'chorus_flower|age=5')
    for x, z, y in [(2, 3, P + 14), (26, 25, P + 20), (25, 2, P + 8)]:
        t.disk(x, y, z, 1.5, 'end_stone'); t.put(x, y + 1, z, 'end_rod')
    return t


reg(vharn_citadel, 'nether', ['#minecraft:is_nether'], 'beard_box', 34, 14, 30320001, height=30, cuts=(4, 14, 26))
reg(vesper_blood_shrine, 'nether', ['minecraft:crimson_forest', 'minecraft:nether_wastes'], 'beard_box', 26, 8, 30320002, height=34, cuts=(3, 14))
reg(hunters_last_stand, 'nether', ['minecraft:soul_sand_valley', 'minecraft:basalt_deltas', 'minecraft:warped_forest'], 'beard_box', 24, 8, 30320003,
    height=34, cuts=(2, 6))
reg(nyx_sanctum, 'end', ['minecraft:end_highlands', 'minecraft:end_midlands'], 'beard_box', 28, 12, 30330001, height=50, cuts=(16, 28, 40))
reg(void_observatory, 'end', ['minecraft:end_highlands', 'minecraft:end_midlands'], 'beard_box', 18, 6, 30330002, height=52, cuts=(17, 30))


# ================================================================ GEHENA
HOUSE = palette.HOUSES


def curtain(t, x1, z1, x2, z2, y0, h, mat, cap, tower_r=4.5, tower_h=None, tower_mat=None, roof=None, roof_h=10, glow=None, gates=('s',),
            gate_w=3, trim=None, mix=None):
    """Two-thick curtain wall with machicolations, crenels, pilasters and four round corner towers."""
    tower_h = tower_h or h + 8
    sb = stair_base(trim or mat) or 'stone_brick'
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            if x in (x1, x1 + 1, x2 - 1, x2) or z in (z1, z1 + 1, z2 - 1, z2):
                t.fill(x, y0, z, x, y0 + h, z, mat)
                if x in (x1, x2) or z in (z1, z2):
                    t.put(x, y0 + h + 1, z, cap if (x + z) % 2 else 'air')
    if mix:
        retex(t, (x1, y0, z1, x2, y0 + h + 1, z2), mat, mix)
    corbel_ring(t, x1, z1, x2, z2, y0 + h - 1, sb)
    ring_trim(t, x1, z1, x2, z2, y0, sb, 'bottom')
    pilasters(t, x1, z1, x2, z2, y0, y0 + h - 3, 6, trim or mat, sb)
    mx, mz = (x1 + x2) // 2, (z1 + z2) // 2
    for g in gates:
        if g == 's':
            t.air(mx - gate_w, y0, z2 - 1, mx + gate_w, y0 + min(h - 2, 7), z2)
        if g == 'n':
            t.air(mx - gate_w, y0, z1, mx + gate_w, y0 + min(h - 2, 7), z1 + 1)
        if g == 'e':
            t.air(x2 - 1, y0, mz - gate_w, x2, y0 + min(h - 2, 7), mz + gate_w)
        if g == 'w':
            t.air(x1, y0, mz - gate_w, x1 + 1, y0 + min(h - 2, 7), mz + gate_w)
    for cx, cz in [(x1, z1), (x2, z1), (x1, z2), (x2, z2)]:
        round_tower(t, cx, cz, y0, y0 + tower_h, tower_r, tower_mat or mat, cap, roof, roof_h, glow, trim, 'iron_bars')


def gothic_hall(t, x1, z1, x2, z2, y0, h, wall, trim, glass, roof, roof_core, axis='z', p=1, butt=None, floor=None, pin=None, mix=None, ridge='iron_bars'):
    """Buttressed hall: stepped buttresses with pinnacles, framed lancets, cornice and plinth, steep roof."""
    sb = stair_base(trim) or 'stone_brick'
    t.fill(x1, y0 - 1, z1, x2, y0 - 1, z2, floor or trim)
    t.walls(x1, y0, z1, x2, y0 + h, z2, wall)
    t.air(x1 + 1, y0, z1 + 1, x2 - 1, y0 + h + 30, z2 - 1)
    if mix:
        retex(t, (x1, y0, z1, x2, y0 + h, z2), wall, mix)
    bsb = stair_base(butt) if butt else None
    if axis == 'z':
        for z in range(z1, z2 + 1, 4):
            for x in (x1, x2):
                t.fill(x, y0, z, x, y0 + h, z, trim)
                if butt:
                    buttress(t, x, z, 'west' if x == x1 else 'east', y0, h - 1, butt, bsb or sb, 2)
                    if pin:
                        pinnacle(t, x + (-1 if x == x1 else 1), y0 + h, z, pin[0], pin[1:], 1)
        for z in range(z1 + 2, z2 - 1, 4):
            for x, o in ((x1, -1), (x2, 1)):
                t.lancet('z', x, z, y0 + 2, h - 4, glass, 1, trim, o)
    else:
        for x in range(x1, x2 + 1, 4):
            for z in (z1, z2):
                t.fill(x, y0, z, x, y0 + h, z, trim)
                if butt:
                    buttress(t, x, z, 'north' if z == z1 else 'south', y0, h - 1, butt, bsb or sb, 2)
                    if pin:
                        pinnacle(t, x, y0 + h, z + (-1 if z == z1 else 1), pin[0], pin[1:], 1)
        for x in range(x1 + 2, x2 - 1, 4):
            for z, o in ((z1, -1), (z2, 1)):
                t.lancet('x', z, x, y0 + 2, h - 4, glass, 1, trim, o)
    ring_trim(t, x1, z1, x2, z2, y0, sb, 'bottom')
    ring_trim(t, x1, z1, x2, z2, y0 + h, sb, 'top')
    return t.gable(x1, z1, x2, z2, y0 + h + 1, axis, roof, roof_core, p, 1, wall, glass, ridge, finial=pin)


def townhouse(t, x, z, w, d, y0, wall, upper, roof, roof_core, glass, lamp, face='south', floors=2, post='dark_oak_log', floor='dark_oak_planks', trim=None):
    """Timber-framed townhouse: masonry ground floor, jettied framed upper floors, cornice, chimney, steep roof."""
    h = floors * 5
    sb = stair_base(trim or wall) or 'stone_brick'
    t.fill(x, y0 - 1, z, x + w - 1, y0 - 1, z + d - 1, floor)
    t.walls(x, y0, z, x + w - 1, y0 + h, z + d - 1, wall)
    t.air(x + 1, y0, z + 1, x + w - 2, y0 + h + 10, z + d - 2)
    for y in range(y0 + 5, y0 + h + 1):
        for xx in range(x, x + w):
            for zz in (z, z + d - 1):
                t.put(xx, y, zz, upper if (xx - x) % 3 else post)
        for zz in range(z, z + d):
            for xx in (x, x + w - 1):
                t.put(xx, y, zz, upper if (zz - z) % 3 else post)
    for f in range(floors):
        t.fill(x + 1, y0 + 5 * f + 4, z + 1, x + w - 2, y0 + 5 * f + 4, z + d - 2, floor) if f < floors - 1 else None
        for xx in range(x + 2, x + w - 2, 3):
            for zz, o in ((z, -1), (z + d - 1, 1)):
                t.put(xx, y0 + 5 * f + 1, zz, glass); t.put(xx, y0 + 5 * f + 2, zz, glass)
                t.soft(xx, y0 + 5 * f, zz + o, stairs(sb, 'south' if o < 0 else 'north', 'top'))
                if f:
                    t.soft(xx, y0 + 5 * f + 3, zz + o, 'spruce_trapdoor|facing=' + ('north' if o < 0 else 'south') + ',half=top,open=true') if False else None
    ring_trim(t, x, z, x + w - 1, z + d - 1, y0 + 4, sb, 'top')
    ring_trim(t, x, z, x + w - 1, z + d - 1, y0, sb, 'bottom')
    dz = z + d - 1 if face == 'south' else z
    mx = x + w // 2
    t.air(mx, y0, dz, mx, y0 + 1, dz)
    t.put(mx, y0 + 2, dz, glass)
    t.put(mx - 1, y0 + 2, dz + (1 if face == 'south' else -1), lamp)
    t.soft(mx + 1, y0, dz + (1 if face == 'south' else -1), 'barrel|facing=up' if (x + z) % 2 else 'flower_pot')
    top = t.gable(x, z, x + w - 1, z + d - 1, y0 + h + 1, 'x' if w >= d else 'z', roof, roof_core, 2 if min(w, d) <= 7 else 1, 1, upper, glass,
                  finial=['iron_bars'])
    chimney(t, x + 1, z + d // 2, y0 + h, top + 2, wall, slab(sb))


def bridge(t, a, b, y, deck, rail, pier, sb, lamp=None, every=5, base=0):
    """Arched bridge from a to b (axis-aligned) at deck height y, piers every `every` blocks down to `base`."""
    (ax, az), (bx, bz) = a, b
    along_x = az == bz
    L_ = abs(bx - ax) if along_x else abs(bz - az)
    sx = (1 if bx > ax else -1) if along_x else 0
    sz = 0 if along_x else (1 if bz > az else -1)
    for i in range(L_ + 1):
        x, z = ax + sx * i, az + sz * i
        for w in (-1, 0, 1):
            X, Z = (x, z + w) if along_x else (x + w, z)
            t.put(X, y, Z, deck)
            t.air(X, y + 1, Z, X, y + 3, Z)
        for w in (-2, 2):
            X, Z = (x, z + w) if along_x else (x + w, z)
            t.put(X, y, Z, pier)
            t.put(X, y + 1, Z, rail if i % every else pier)
            if i % every == 0 and lamp:
                t.put(X, y + 2, Z, lamp)
        k = i % every
        if k == 0:
            for w in (-2, -1, 0, 1, 2):
                X, Z = (x, z + w) if along_x else (x + w, z)
                t.fill(X, base, Z, X, y - 1, Z, pier)
        else:
            # arch soffit: upside-down stairs springing from the piers
            arch = min(k, every - k)
            for w in (-2, -1, 0, 1, 2):
                X, Z = (x, z + w) if along_x else (x + w, z)
                if arch == 1:
                    f = (('west' if k == 1 else 'east') if along_x else ('north' if k == 1 else 'south'))
                    if sx < 0 or sz < 0:
                        f = OPP[f]
                    t.put(X, y - 1, Z, stairs(sb, f, 'top'))
                    t.put(X, y - 2, Z, pier if False else 'air') if False else None


def thorn_court():
    """Court of Thorns: a rose-stone palace city of the Thornlands with green-slate roofs, thornwood timber,
    bridges from the palace to the walls, rose gardens and a Crimson Gate in the south plaza."""
    V = L['vesper']
    t = T('thorn_court', 88, 80, 88, 0, 401)
    RB, RS, GB = n('rosestone_bricks'), n('rosestone'), n('gravemire_bricks')
    RBs, GBs = n('rosestone_brick'), n('gravemire_brick')
    TWL, TWP, MWL, MWP = n('thornwood_log'), n('thornwood_planks'), n('mournwood_log'), n('mournwood_planks')
    BULB = n('thornglow_bulb')
    RMIX = [(RB, 62), (RS, 8), ('polished_granite', 6), ('granite', 3), (n('vesper_bricks'), 3)]
    t.trim = GBs
    t.jamb = GB
    t.mull = 'nether_brick_wall'
    for x in range(88):
        for z in range(88):
            t.put(x, 0, z, t.r.choices(['crimson_nylium', n('dusk_sod'), 'netherrack', RS, 'crimson_nylium'], [5, 3, 2, 1, 5])[0])
    # streets
    for x in range(88):
        for z in range(88):
            if abs(x - 44) <= 2 or abs(z - 44) <= 2 or (8 <= x <= 79 and z in (14, 15, 72, 73)) or (8 <= z <= 79 and x in (14, 15, 72, 73)):
                t.put(x, 0, z, t.r.choices([n('night_road'), 'polished_blackstone_bricks', RB, 'cracked_polished_blackstone_bricks'], [6, 2, 2, 1])[0])
    # ---- thorned curtain wall with round towers and green spires
    curtain(t, 4, 4, 83, 83, 1, 11, RB, 'nether_brick_wall', 5.5, 24, RB, GB, 14, [BULB, 'lightning_rod'], ('s', 'n', 'e', 'w'), 3, GB, RMIX)
    for x in range(2, 86):
        for z in range(2, 86):
            if (x in (2, 85) or z in (2, 85)) and (x + z) % 2 == 0:
                t.put(x, 1, z, n('thorn_bramble'))
    for x in range(6, 82, 3):
        for z in (3, 84):
            if x % 2 and t.at(x, 10, z) in (None, 'air'):
                t.put(x, 10, z, n('blood_vine')); t.put(x, 9, z, n('blood_vine'))
    # gatehouses: twin pylons, a portcullis of bars, banners, bulbs
    for mx, mz, f in [(44, 83, 'south'), (44, 4, 'north'), (83, 44, 'east'), (4, 44, 'west')]:
        dx, dz = DIRS[f]
        for s_ in (-5, 5):
            px, pz = (mx + s_, mz) if dz else (mx, mz + s_)
            for q in (-1, 0, 1):
                qx, qz = (px + q * (1 if dz else 0), pz + q * (0 if dz else 1))
                for y in range(1, 19):
                    t.put(qx, y, qz, RB if q else GB)
                    t.put(qx - dx, y, qz - dz, RB)
            t.put(px, 19, pz, GB)
            pinnacle(t, px, 20, pz, 'nether_brick_wall', [BULB, 'lightning_rod'], 2)
            t.put(px + dx, 13, pz + dz, V.banner(f))
            gargoyle(t, px + dx, 18, pz + dz, f)
        for s_ in range(-4, 5):
            X, Z = (mx + s_, mz) if dz else (mx, mz + s_)
            t.put(X, 12, Z, GB)
            t.put(X, 13, Z, RB if s_ % 2 else 'nether_brick_wall')
            if abs(s_) <= 3:
                t.put(X, 9, Z, 'iron_bars'); t.put(X, 10, Z, 'iron_bars')
                t.put(X, 11, Z, stairs(GBs, 'east' if s_ < 0 else 'west', 'top') if abs(s_) == 3 else GB)
    # ---- central palace: buttressed cross hall, four towers, crossing spire
    PIN = ['nether_brick_wall', BULB, 'lightning_rod']
    gothic_hall(t, 32, 22, 56, 50, 2, 16, RB, GB, V.pane, GBs, GB, 'z', 1, RB, 'polished_blackstone', PIN, RMIX)
    gothic_hall(t, 24, 30, 64, 42, 2, 14, RB, GB, V.pane, GBs, GB, 'x', 1, RB, 'polished_blackstone', PIN, RMIX)
    t.air(33, 2, 31, 55, 16, 41)
    t.fill(31, 1, 21, 57, 1, 51, 'polished_blackstone_bricks')
    retex_shapes(t, (20, 10, 18, 68, 60, 54), GBs, [(GBs, 12), (n('mournwood'), 1)])
    for cx, cz, hh in [(32, 22, 36), (56, 22, 36), (32, 50, 30), (56, 50, 30)]:
        round_tower(t, cx, cz, 2, hh, 3.8, RB, 'nether_brick_wall', GB, 14, [BULB, 'iron_bars', 'lightning_rod'], GB, V.pane)
        retex(t, (cx - 5, 2, cz - 5, cx + 5, hh + 1, cz + 5), RB, RMIX)
        for y in range(6, hh, 6):
            for dx, dz in [(3, 0), (-3, 0), (0, 3), (0, -3)]:
                t.put(cx + dx, y, cz + dz, V.glass)
    # crossing: octagonal lantern tower with a tall spire
    t.cyl(44, 29, 36, 38, 4.6, RB, 1.2)
    for y in range(29, 39):
        t.disk(44, y, 36, 3.4, 'air')
    for i in range(8):
        a = i * math.pi / 4
        x, z = 44 + round(math.cos(a) * 4.4), 36 + round(math.sin(a) * 4.4)
        t.fill(x, 31, z, x, 36, z, V.pane)
        t.put(x, 37, z, GB)
    for (x, z) in t.ring_cells(44, 36, 5.2):
        dx, dz = x - 44, z - 36
        f = ('west' if dx > 0 else 'east') if abs(dx) >= abs(dz) else ('north' if dz > 0 else 'south')
        t.soft(x, 38, z, stairs(GBs, f, 'top'))
        t.soft(x, 39, z, 'nether_brick_wall')
    t.cone(44, 40, 36, 5, 24, GB, [BULB, 'iron_bars', 'iron_bars', 'lightning_rod'])
    # ---- bridges from the palace transepts and the north front out to the walls
    bridge(t, (23, 36), (6, 36), 12, 'polished_blackstone_bricks', 'nether_brick_wall', RB, RBs, V.lantern('north'), 5, 1)
    bridge(t, (65, 36), (82, 36), 12, 'polished_blackstone_bricks', 'nether_brick_wall', RB, RBs, V.lantern('north'), 5, 1)
    bridge(t, (44, 21), (44, 6), 12, 'polished_blackstone_bricks', 'nether_brick_wall', RB, RBs, V.lantern('north'), 5, 1)
    for x, z in ((24, 36), (64, 36)):
        t.air(x, 13, z - 1, x, 15, z + 1)
        t.put(x, 16, z, GB)
    t.air(43, 13, 22, 45, 15, 22)
    for x, z, ax in ((6, 36, 'z'), (82, 36, 'z'), (44, 6, 'x')):
        for w in (-1, 0, 1):
            X, Z = (x, z + w) if ax == 'z' else (x + w, z)
            t.put(X, 12, Z, 'polished_blackstone_bricks')
    # ---- throne room
    def fl(x, z):
        return 'red_nether_bricks' if (x + z) % 4 == 0 else 'polished_blackstone' if (x + z) % 2 else TWP
    for x in range(33, 56):
        for z in range(23, 50):
            t.put(x, 1, z, fl(x, z))
    for z in range(24, 50):
        for x in (43, 44, 45):
            t.put(x, 2, z, 'red_carpet' if x == 44 or z % 4 else 'black_carpet')
    t.fill(38, 2, 23, 50, 3, 26, 'polished_blackstone_bricks')
    for x in range(38, 51):
        t.put(x, 3, 27, stairs('polished_blackstone_brick', 'north'))
    t.put(44, 4, 24, prop('velvet_throne', 'south'))
    t.put(42, 4, 24, prop('velvet_throne', 'south')); t.put(46, 4, 24, prop('velvet_throne', 'south'))
    t.fill(41, 4, 23, 47, 14, 23, VELVET)
    t.rose('x', 23, 44, 10, 2.6, GB, lambda d, th: V.glass, BULB)
    t.fill(43, 15, 23, 45, 16, 23, 'gold_block')
    for x in (40, 48):
        t.put(x, 4, 25, prop('gothic_candelabra', 'south'))
        t.put(x, 4, 23, n('blood_brazier'))
    for z in range(28, 50, 5):
        t.chandelier(44, 17, z, prop('crimson_chandelier'), 3)
        for x in (35, 53):
            t.pillar(x, z, 2, 15, 'polished_blackstone_bricks', 'chiseled_polished_blackstone', 'chiseled_polished_blackstone')
            t.put(x + (1 if x < 44 else -1), 6, z, V.lantern('north'))
            t.put(x + (1 if x < 44 else -1), 9, z, V.banner('east' if x < 44 else 'west'))
    for x in range(34, 55):
        for z in (24, 49):
            t.put(x, 9, z, 'polished_blackstone_bricks')
            t.put(x, 10, z + (1 if z == 24 else -1), 'nether_brick_fence' if x % 2 else 'nether_brick_wall')
    t.altar(30, 1, 36, 'polished_blackstone_bricks', None, 'red', 'polished_blackstone_wall', 'red_carpet')
    t.altar(58, 1, 36, 'polished_blackstone_bricks', None, 'red', 'polished_blackstone_wall', 'red_carpet')
    t.chest(36, 2, 24, 'thorn_court', 'south'); t.chest(52, 2, 24, 'thorn_court', 'south')
    t.put(34, 2, 26, n('hemomancy_table')); t.put(54, 2, 26, n('blood_press'))
    t.air(42, 2, 50, 46, 9, 50)
    for x in range(41, 48):
        t.put(x, 10, 50, stairs(GBs, 'west' if x < 44 else 'east', 'top') if x in (41, 47) else GB)
    t.put(44, 11, 50, BULB)
    for x in (41, 47):
        t.fill(x, 2, 51, x, 9, 51, GB)
        pinnacle(t, x, 10, 51, 'nether_brick_wall', [BULB], 1)
    t.air(24, 2, 35, 24, 6, 37); t.air(64, 2, 35, 64, 6, 37)
    # ---- blood fountain and the Crimson Gate in the south plaza
    t.disk(44, 0, 62, 6, 'polished_blackstone_bricks')
    t.ring(44, 0, 62, 6, RB, 1)
    t.ring(44, 1, 62, 5, slab(RBs), 1)
    t.disk(44, 1, 62, 4, n('blood_basin') + '|blood=4,powered=false')
    t.fill(44, 1, 62, 44, 5, 62, 'polished_blackstone_bricks')
    for dx, dz, f in [(1, 0, 'east'), (-1, 0, 'west'), (0, 1, 'south'), (0, -1, 'north')]:
        t.put(44 + dx, 4, 62 + dz, prop('bat_gargoyle', f))
    t.put(44, 6, 62, BULB)
    crimson_gate(t, 43, 2, 69, 'x', False, True, 'polished_blackstone_bricks', 'polished_blackstone_brick')
    for x in (38, 50):
        t.fill(x, 1, 69, x, 6, 69, RB)
        pinnacle(t, x, 7, 69, 'nether_brick_wall', [V.lantern('north')], 1)
    # ---- townhouses in the four quarters: rose-stone ground floors, thornwood/mournwood frames
    plots = [(9, 9, 10, 9), (20, 9, 9, 10), (60, 9, 9, 9), (70, 9, 11, 10), (9, 20, 9, 10), (74, 20, 9, 10),
             (9, 58, 10, 9), (20, 60, 9, 9), (60, 60, 9, 9), (71, 58, 10, 10), (9, 74, 11, 9), (66, 74, 10, 9)]
    for i, (x, z, w, d) in enumerate(plots):
        if x > 78 or z > 78:
            continue
        mournish = i % 2
        townhouse(t, x, z, w, d, 1, RB, MWP if mournish else TWP, GBs, GB, V.pane, V.lantern('south'), 'south' if z < 44 else 'north',
                  2 + (i % 3 == 0), MWL if mournish else TWL, 'dark_oak_planks', GB)
        retex(t, (x, 1, z, x + w - 1, 5, z + d - 1), RB, RMIX)
        if i % 4 == 0:
            t.chest(x + 1, 1, z + 1, 'thorn_court', 'south')
        if i % 3 == 1:
            t.put(x + w - 2, 1, z + 1, n('wine_rack') + '|facing=south' if False else prop('wine_rack', 'south'))
            t.put(x + 2, 1, z + d - 2, prop('velvet_chair', 'north'))
            t.put(x + 3, 1, z + d - 2, prop('dining_table'))
    # ---- rose gardens with thornwood trees, hedges and bulbs
    for gx, gz in [(22, 24), (66, 24), (22, 48), (66, 48)]:
        for x in range(gx - 4, gx + 5):
            for z in range(gz - 4, gz + 5):
                t.put(x, 0, z, n('dusk_sod') if (x + z) % 3 else 'crimson_nylium')
                if (x + z) % 2 and max(abs(x - gx), abs(z - gz)) > 1:
                    t.put(x, 1, z, t.r.choice([n('bloodrose') + '|age=3', n('mourning_lily'), n('crimson_fern'), n('bloodrose') + '|age=3']))
        for x in range(gx - 5, gx + 6):
            for z in range(gz - 5, gz + 6):
                if max(abs(x - gx), abs(z - gz)) == 5 and not (x == gx or z == gz):
                    t.put(x, 1, z, leaves(n('thornwood_leaves')))
        tree2(t, gx, 1, gz, 6, TWL, n('thornwood_leaves'), 2.6)
        for dx, dz in [(-4, -4), (4, -4), (-4, 4), (4, 4)]:
            t.put(gx + dx, 1, gz + dz, RB); t.put(gx + dx, 2, gz + dz, BULB)
    # outside the walls: bramble thickets and mournwood trees
    for x, z in [(1, 20), (86, 30), (20, 86), (70, 1), (1, 70), (86, 66)]:
        bush(t, x, 1, z, n('mournwood_leaves'), 1.4)
    scatter(t, 0, 0, 87, 87, 0, [n('thorn_bramble'), n('crimson_fern'), n('mourning_lily'), 'crimson_roots', 'nether_sprouts'], .07,
            on=('crimson_nylium', 'noctis:dusk_sod', 'netherrack'))
    overgrow(t, (0, 2, 0, 87, 40, 87), .015, 'weeping_vines', 0) if False else None
    for x, z in [(44, 76), (30, 60), (58, 60)]:
        t.post(x, 1, z, 'vesper')
    return t


def ivory_keep():
    Mh = L['moonhowl']
    t = T('ivory_keep', 76, 72, 76, 0, 411)
    Q, QB, CAL = 'quartz_block', 'quartz_bricks', 'calcite'
    for x in range(76):
        for z in range(76):
            t.put(x, 0, z, t.r.choice(['snow_block', 'calcite', 'packed_ice', 'snow_block']))
    cx = cz = 38
    # terraces and mirror pools
    t.disk(cx, 0, cz, 33, 'smooth_quartz')
    for x in range(76):
        for z in range(76):
            d = math.hypot(x - cx, z - cz)
            if 26 < d < 31 and not (abs(x - cx) <= 3 or abs(z - cz) <= 3):
                t.put(x, 0, z, 'water')
            if 25.5 < d <= 26.5 or 31 <= d < 32:
                t.put(x, 1, z, 'quartz_slab|type=bottom')
    for x in range(cx - 3, cx + 4):
        for z in range(cz, 76):
            t.put(x, 0, z, QB if x in (cx - 3, cx + 3) else 'polished_diorite')
    # low glass curtain with silver posts
    for i in range(48):
        a = i * math.pi / 24
        x, z = cx + round(math.cos(a) * 22), cz + round(math.sin(a) * 22)
        if abs(x - cx) <= 3 and z > cz:
            continue
        t.fill(x, 1, z, x, 6, z, 'iron_block' if i % 3 == 0 else 'white_stained_glass')
        t.put(x, 7, z, 'quartz_slab|type=bottom' if i % 3 else Mh.lantern('north'))
    # central keep 17x17, tall, glass faces
    x1, z1, x2, z2 = cx - 8, cz - 8, cx + 8, cz + 8
    H = 46
    t.fill(x1, 0, z1, x2, 0, z2, QB)
    for y in range(1, H + 1):
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                if x in (x1, x2) or z in (z1, z2):
                    u = x - x1 if z in (z1, z2) else z - z1
                    k = Q
                    if u in (0, 16, 8) or y % 8 == 0:
                        k = 'quartz_pillar' if y % 8 else QB
                    elif u % 2 == 1 and y % 8 not in (0, 1):
                        k = Mh.pane
                    elif y % 8 not in (0, 1):
                        k = 'light_blue_stained_glass' if (u + y) % 5 else 'iron_block'
                    t.put(x, y, z, k)
                else:
                    t.put(x, y, z, 'air')
    for y in range(8, H, 8):
        t.fill(x1 + 1, y, z1 + 1, x2 - 1, y, z2 - 1, 'smooth_quartz')
        t.disk(cx, y, cz, 2, 'air')
    t.spiral(t.ring_cells(cx, cz, 2.6), 1, H - 1, 'quartz', 'quartz_block')
    t.fill(cx, 1, cz, cx, H, cz, 'quartz_pillar')
    for y in range(8, H, 8):
        t.chandelier(cx + 5, y + 7, cz + 5, Mh.lantern('north'), 1)
        t.chandelier(cx - 5, y + 7, cz - 5, Mh.lantern('north'), 1)
    # crown and spire
    for x in range(x1 - 1, x2 + 2):
        for z in range(z1 - 1, z2 + 2):
            if x in (x1 - 1, x2 + 1) or z in (z1 - 1, z2 + 1):
                f = 'south' if z == z1 - 1 else 'north' if z == z2 + 1 else 'east' if x == x1 - 1 else 'west'
                t.put(x, H, z, stairs('quartz', f, 'top'))
                t.put(x, H + 1, z, QB if (x + z) % 2 else 'iron_bars')
    t.fill(x1, H, z1, x2, H, z2, QB)
    t.cone(cx, H + 1, cz, 6.5, 18, 'white_stained_glass', 'lightning_rod', None)
    t.fill(cx, H + 1, cz, cx, H + 18, cz, 'iron_block')
    # throne hall on the ground floor
    t.fill(cx - 3, 1, z1 + 1, cx + 3, 1, z1 + 4, 'smooth_quartz')
    t.put(cx, 2, z1 + 2, n('velvet_throne') + '|facing=south')
    t.put(cx - 2, 2, z1 + 2, Mh.lantern('south')); t.put(cx + 2, 2, z1 + 2, Mh.lantern('south'))
    t.air(cx - 1, 1, z2, cx + 1, 4, z2)
    t.altar(cx, 0, cz + 4, 'smooth_quartz', None, 'light_blue', 'quartz_pillar', 'light_blue_carpet')
    t.fill(cx, 1, cz, cx, 1, cz, 'quartz_pillar')
    t.chest(x1 + 1, 1, z1 + 1, 'ivory_keep', 'south'); t.chest(x2 - 1, 1, z1 + 1, 'ivory_keep', 'south')
    t.chest(x1 + 1, 25, z1 + 1, 'ivory_keep', 'south')
    # four slender towers with silver needles and glass skybridges
    for tx, tz in [(cx - 18, cz - 18), (cx + 18, cz - 18), (cx - 18, cz + 18), (cx + 18, cz + 18)]:
        t.cyl(tx, 1, tz, 38, 3.4, Q, 1.2)
        for y in range(1, 39):
            t.disk(tx, y, tz, 2.2, 'air')
            if y % 5 == 0:
                for dx, dz in [(3, 0), (-3, 0), (0, 3), (0, -3)]:
                    t.put(tx + dx, y, tz + dz, Mh.glass); t.put(tx + dx, y + 1, tz + dz, Mh.glass)
        t.spiral(t.ring_cells(tx, tz, 2), 1, 37, 'quartz', QB)
        t.ring(tx, 39, tz, 4.2, 'iron_bars', 1)
        t.disk(tx, 38, tz, 4.2, QB)
        t.cone(tx, 39, tz, 3, 14, 'iron_block', 'lightning_rod')
        # skybridge to the keep at y=24
        sx, sz = (1 if tx < cx else -1), (1 if tz < cz else -1)
        x, z = tx, tz
        while abs(x - cx) > 8 or abs(z - cz) > 8:
            for dd in (-1, 0, 1):
                t.put(x + dd, 24, z, 'smooth_quartz'); t.put(x, 24, z + dd, 'smooth_quartz')
            t.put(x, 25, z, 'air'); t.put(x, 26, z, 'air')
            for dd in (-1, 1):
                t.put(x + dd, 27, z, 'white_stained_glass'); t.put(x, 27, z + dd, 'white_stained_glass')
            t.put(x, 27, z, 'white_stained_glass')
            x += sx if abs(x - cx) > 8 else 0
            z += sz if abs(z - cz) > 8 else 0
        t.air(x, 25, z, x, 26, z)
    # gatehouse arch to the south
    for x in (cx - 5, cx + 5):
        t.fill(x, 1, 66, x + (1 if x < cx else -1), 16, 68, Q)
        t.put(x, 17, 67, Mh.lantern('north'))
    for dx in range(-5, 6):
        y = 12 + int(math.sqrt(max(0, 25 - dx * dx)) * .6)
        t.fill(cx + dx, y, 66, cx + dx, 16, 68, QB)
    t.rose('x', 67, cx, 10, 2.6, 'iron_block', Mh.glass, 'sea_lantern')
    for x, z in [(cx, 60), (cx - 10, 50), (cx + 10, 50)]:
        t.post(x, 1, z, 'vesper')
    # ---- Gehena materials: ivorite masonry, mirrorstone dressings, bonewood and glasswillow timber
    IB, IV, MB, MS = n('ivorite_bricks'), n('ivorite'), n('mirrorstone_bricks'), n('mirrorstone')
    WISP = n('spiritwisp_block')
    IMIX = [(IB, 60), (IV, 10), ('calcite', 6), ('bone_block', 2)]
    restyle(t, (0, 0, 0, 75, 71, 75), {'quartz_block': IMIX, 'quartz_bricks': [(MB, 70), (MS, 10)], 'smooth_quartz': [(MB, 6), (IB, 4)],
                                        'calcite': [(IV, 5), ('calcite', 5)], 'sea_lantern': WISP, 'snow_block': [('snow_block', 8), (IV, 1)]},
            {'quartz': n('ivorite_brick'), 'smooth_quartz': n('mirrorstone_brick')})
    t.trim = n('mirrorstone_brick')
    # keep: buttressed corners, string courses, pinnacles at the crown
    for x, z in [(x1, z1), (x2, z1), (x1, z2), (x2, z2)]:
        for o in (('north' if z == z1 else 'south'), ('west' if x == x1 else 'east')):
            buttress(t, x, z, o, 1, 30, MB, n('mirrorstone_brick'), 3)
        pinnacle(t, x, H + 2, z, 'iron_bars', [WISP, 'lightning_rod'], 2, MB)
    for y in (8, 24, 40):
        ring_trim(t, x1, z1, x2, z2, y, n('mirrorstone_brick'), 'top', need_wall=False)
    # towers: ghostroot curtains and pale crystal clusters
    for tx, tz in [(cx - 18, cz - 18), (cx + 18, cz - 18), (cx - 18, cz + 18), (cx + 18, cz + 18)]:
        for (x, z) in t.ring_cells(tx, tz, 4.0):
            dx, dz = x - tx, z - tz
            f = ('west' if dx > 0 else 'east') if abs(dx) >= abs(dz) else ('north' if dz > 0 else 'south')
            t.soft(x, 20, z, stairs(n('mirrorstone_brick'), f, 'top'))
            t.soft(x, 1, z, stairs(n('ivorite_brick'), f))
            if t.r.random() < .25:
                for k in range(t.r.randint(1, 4)):
                    t.soft(x, 37 - k, z, n('ghostroot'))
        t.put(tx, 39, tz, WISP) if False else None
    # mirror pools: lotus, crystal islets; bonewood groves and glasswillows in the snow
    for x in range(76):
        for z in range(76):
            if t.at(x, 0, z) == 'water' and t.r.random() < .08:
                t.put(x, 1, z, n('mirror_lotus') if False else 'lily_pad')
    for i in range(10):
        a = i * 2 * math.pi / 10 + .2
        x, z = cx + round(math.cos(a) * 28.5), cz + round(math.sin(a) * 28.5)
        if t.at(x, 0, z) == 'water':
            t.put(x, 0, z, MS); t.put(x, 1, z, n('pale_crystal') + '|facing=up,waterlogged=false')
    for x, z in [(6, 6), (69, 6), (6, 69), (69, 69), (3, 38), (72, 38), (38, 3)]:
        tree2(t, x, 1, z, 8, n('bonewood_log'), n('bonewood_leaves'), 2.8)
    for x, z in [(14, 60), (62, 60), (14, 16), (62, 16)]:
        tree2(t, x, 1, z, 7, n('glasswillow_log'), n('glasswillow_leaves'), 3.0)
        for k in range(6):
            a = k * math.pi / 3
            for d in range(1, 4):
                t.soft(x + round(math.cos(a) * 3), 7 - d, z + round(math.sin(a) * 3), leaves(n('glasswillow_leaves')))
    scatter(t, 0, 0, 75, 75, 0, [n('pale_thistle'), n('bone_reed'), 'snow|layers=1', n('frost_lichen') if False else n('pale_thistle')], .06,
            on=('snow_block', 'calcite', 'packed_ice', 'noctis:ivorite'))
    # inside: a silver court on the ground floor, a pale library above
    for y in (9, 17):
        shelves(t, 'x', z1 + 1, x1 + 2, x1 + 6, y, 3, 'south')
        shelves(t, 'x', z1 + 1, x2 - 6, x2 - 2, y, 3, 'south')
        t.put(cx - 4, y, cz + 4, 'lectern|facing=north'); t.put(cx + 4, y, cz + 4, prop('velvet_chair', 'north'))
    for x, z in [(x1 + 2, z2 - 2), (x2 - 2, z2 - 2)]:
        t.put(x, 1, z, MB); t.put(x, 2, z, n('pale_crystal') + '|facing=up,waterlogged=false')
    rug(t, cx - 2, z1 + 5, cx + 2, z2 - 6, 1, 'light_blue', 'white')
    sp = t.ring_cells(cx, cz, 2.6)                          # the altars and their carpets laid later overwrote the first steps of the stair: put them back
    for i in range(4):
        (px, pz), (qx, qz) = sp[i % len(sp)], sp[(i + 1) % len(sp)]
        t.put(px, 1 + i, pz, n('ivorite_brick_stairs') + '|facing=' + ('east' if qx > px else 'west' if qx < px else 'south' if qz > pz else 'north') + ',half=bottom')
        t.put(px, i, pz, n('ivorite_bricks')) if i else None
        for h in range(1, 4):
            t.put(px, 1 + i + h, pz, 'air')
    return t


def cinder_palace():
    Bm, Dr = L['bloodmaw'], L['draugr']
    t = T('cinder_palace', 78, 60, 78, 0, 421)
    cx = cz = 39
    for x in range(78):
        for z in range(78):
            t.put(x, 0, z, t.r.choice(['blackstone', 'basalt|axis=y', 'magma_block', 'blackstone', 'smooth_basalt']))
    # three stepped terraces (ziggurat)
    tiers = [(34, 0, 7, 'polished_blackstone_bricks'), (24, 7, 8, Dr.bricks), (15, 15, 9, 'polished_blackstone_bricks')]
    for r, y0, h, mat in tiers:
        t.fill(cx - r, y0 + 1, cz - r, cx + r, y0 + h, cz + r, mat)
        for x in range(cx - r, cx + r + 1):
            for z in range(cz - r, cz + r + 1):
                if x in (cx - r, cx + r) or z in (cz - r, cz + r):
                    t.put(x, y0 + h + 1, z, 'polished_blackstone_wall' if (x + z) % 4 else Bm.lantern('north'))
                    if (x + z) % 6 == 0:
                        t.fill(x, y0 + 2, z, x, y0 + h - 1, z, 'polished_basalt')
                    if (x + z) % 6 == 3 and y0 + 3 < y0 + h - 1:
                        t.put(x, y0 + 3, z, Bm.glass); t.put(x, y0 + 4, z, Bm.glass)
        t.fill(cx - r + 1, y0 + h, cz - r + 1, cx + r - 1, y0 + h, cz + r - 1, 'polished_blackstone')
    # grand stair up the south faces
    for i in range(24):
        y = i + 1
        z = cz + 34 - (i if i < 7 else i + 3 if i < 15 else i + 5)
        if y > 24 or z < cz:
            break
        for x in range(cx - 3, cx + 4):
            t.put(x, y, z, stairs('polished_blackstone_brick', 'north'))
            t.air(x, y + 1, z, x, y + 4, z)
    # lava falls on the four faces from the caldera
    for dx, dz in [(0, -1), (1, 0), (-1, 0)]:
        for k in range(-1, 2):
            for s in range(0, 34):
                x, z = cx + dx * s + (k if dz else 0), cz + dz * s + (k if dx else 0)
                r_ = max(abs(x - cx), abs(z - cz))
                top = 24 if r_ <= 15 else 15 if r_ <= 24 else 7
                if r_ in (15, 24, 34):
                    t.fill(x, 1, z, x, top, z, 'magma_block')
                if r_ > 15:
                    t.put(x, top, z, 'lava')
    # caldera hall on top: forge-throne room
    x1, z1, x2, z2 = cx - 12, cz - 12, cx + 12, cz + 12
    t.walls(x1, 25, z1, x2, 38, z2, 'polished_blackstone_bricks')
    t.air(x1 + 1, 25, z1 + 1, x2 - 1, 44, z2 - 1)
    for x in range(x1, x2 + 1, 4):
        for z in (z1, z2):
            t.fill(x, 25, z, x, 41, z, 'polished_basalt'); t.put(x, 42, z, 'magma_block'); t.put(x, 43, z, 'fire')
    for z in range(z1, z2 + 1, 4):
        for x in (x1, x2):
            t.fill(x, 25, z, x, 41, z, 'polished_basalt'); t.put(x, 42, z, 'magma_block'); t.put(x, 43, z, 'fire')
    for x in range(x1 + 2, x2 - 1, 4):
        for z in (z1, z2):
            t.lancet('x', z, x, 27, 8, Bm.pane, 1, 'gilded_blackstone', 0)
    for z in range(z1 + 2, z2 - 1, 4):
        for x in (x1, x2):
            t.lancet('z', x, z, 27, 8, Bm.pane, 1, 'gilded_blackstone', 0)
    t.air(cx - 2, 25, z2, cx + 2, 30, z2)
    t.hip(x1, z1, x2, z2, 39, 'blackstone', 'blackstone', 1, 1)
    t.disk(cx, 39, cz, 4, 'air')
    t.disk(cx, 40, cz, 6, 'air')
    t.ring(cx, 39, cz, 4.5, 'iron_bars', 1)
    # caldera: lava pool in the floor beneath the oculus
    t.disk(cx, 24, cz, 3.5, 'lava')
    t.ring(cx, 25, cz, 4.4, 'polished_blackstone_wall', 1)
    for x in range(x1 + 1, x2):
        for z in range(z1 + 1, z2):
            if math.hypot(x - cx, z - cz) > 4.5:
                t.put(x, 24, z, 'polished_blackstone' if (x + z) % 2 else 'gilded_blackstone' if (x * z) % 7 == 0 else 'polished_basalt')
    # forges along the walls
    for i, x in enumerate(range(x1 + 2, x2 - 1, 3)):
        k = ['blast_furnace|facing=south', 'anvil|facing=east', n('runeforge'), 'smithing_table', 'blast_furnace|facing=south', 'grindstone|face=floor,facing=north'][i % 6]
        t.put(x, 25, z1 + 1, k)
    for z in range(z1 + 3, z2 - 2, 4):
        t.put(x1 + 1, 25, z, n('runeforge')); t.put(x2 - 1, 25, z, 'blast_furnace|facing=west')
        t.put(x1 + 1, 28, z, Bm.lantern('east')); t.put(x2 - 1, 28, z, Bm.lantern('west'))
    t.fill(cx - 3, 25, z1 + 1, cx + 3, 25, z1 + 3, 'gilded_blackstone')
    t.put(cx, 26, z1 + 2, n('velvet_throne') + '|facing=south')
    t.fill(cx - 1, 26, z1 + 1, cx + 1, 34, z1 + 1, 'gold_block')
    t.altar(cx, 24, cz + 7, 'gilded_blackstone', None, 'orange', 'polished_blackstone_wall')
    t.chest(x1 + 2, 25, z2 - 2, 'cinder_palace', 'north'); t.chest(x2 - 2, 25, z2 - 2, 'cinder_palace', 'north')
    t.put(cx - 4, 28, z1 + 1, Bm.banner('south')); t.put(cx + 4, 28, z1 + 1, Bm.banner('south'))
    # chimney stacks at the terrace corners
    for x, z in [(cx - 24, cz - 24), (cx + 24, cz - 24), (cx - 24, cz + 24), (cx + 24, cz + 24)]:
        t.fill(x - 1, 16, z - 1, x + 1, 34, z + 1, Dr.bricks)
        t.put(x, 34, z, 'magma_block'); t.put(x, 35, z, 'campfire|lit=true')
        t.put(x, 33, z, 'air')
    # lower terrace workshops
    for x, z in [(cx - 30, cz - 20), (cx + 28, cz - 20), (cx - 30, cz + 14), (cx + 28, cz + 14)]:
        t.fill(x, 8, z, x + 2, 8, z + 4, 'polished_blackstone')
        t.put(x, 9, z, 'anvil|facing=north'); t.put(x + 2, 9, z, 'blast_furnace|facing=west'); t.put(x + 1, 9, z + 4, Bm.lantern('north'))
        t.chest(x + 1, 9, z + 2, 'cinder_palace', 'west', True)
    for x, z in [(cx, cz + 36), (cx - 8, cz + 36), (cx + 8, cz + 36)]:
        t.post(x, 1, z, 'vesper')
    # ---- Gehena materials: cinderslate terraces, spirestone hall, cinderwood beams, ember light
    CB, CS, SB, SS = n('cinderslate_bricks'), n('cinderslate'), n('spirestone_bricks'), n('spirestone')
    EMB = n('ember_coal_block')
    restyle(t, (0, 1, 0, 77, 59, 77), {'polished_blackstone_bricks': [(CB, 60), (CS, 8), ('cracked_polished_blackstone_bricks', 4), ('polished_blackstone_bricks', 6)],
                                        'polished_blackstone': [(CS, 5), ('polished_blackstone', 3)],
                                        'blackstone': [(SB, 6), (SS, 2)], 'polished_basalt': [(SB, 1), ('polished_basalt', 2)]},
            {'polished_blackstone_brick': n('cinderslate_brick'), 'blackstone': n('spirestone_brick')})
    t.trim = n('cinderslate_brick')
    for r, y0, h, mat in tiers:
        ring_trim(t, cx - r, cz - r, cx + r, cz + r, y0 + h - 1, n('cinderslate_brick'), 'top', need_wall=False)
        for x in range(cx - r, cx + r + 1, 6):
            for z in (cz - r, cz + r):
                t.put(x, y0 + h + 1, z, EMB)
    for x in range(x1, x2 + 1, 4):
        for z in (z1, z2):
            t.put(x, 42, z, EMB); t.put(x, 43, z, 'fire') if False else None
    # cinderwood forge-halls on the second terrace, stalactites under the caldera eaves
    for x0, z0 in ((cx - 21, cz - 6), (cx + 15, cz - 6)):
        t.fill(x0, 16, z0, x0 + 6, 16, z0 + 12, n('cinderwood_planks'))
        t.walls(x0, 17, z0, x0 + 6, 20, z0 + 12, CB)
        for zz in range(z0, z0 + 13, 3):
            t.fill(x0, 17, zz, x0, 20, zz, n('cinderwood_log')); t.fill(x0 + 6, 17, zz, x0 + 6, 20, zz, n('cinderwood_log'))
        t.air(x0 + 1, 17, z0 + 1, x0 + 5, 21, z0 + 11)
        t.air(x0 + 3, 17, z0, x0 + 3, 18, z0)
        t.gable(x0, z0, x0 + 6, z0 + 12, 21, 'z', n('cinderwood'), n('cinderwood_planks'), 2, 1, CB, Bm.pane)
        t.put(x0 + 1, 17, z0 + 2, n('runeforge')); t.put(x0 + 5, 17, z0 + 4, 'anvil|facing=north')
        t.put(x0 + 1, 17, z0 + 8, 'blast_furnace|facing=east'); t.put(x0 + 5, 17, z0 + 10, 'smithing_table')
        t.chandelier(x0 + 3, 23, z0 + 6, Bm.lantern('north'), 2)
    for (x, z) in t.ring_cells(cx, cz, 13):
        if t.r.random() < .3:
            t.soft(x, 37, z, n('obsidian_stalactite'))
    for i in range(30):
        x, z = t.r.randrange(2, 76), t.r.randrange(2, 76)
        if max(abs(x - cx), abs(z - cz)) > 35 and t.at(x, 1, z) in (None, 'air'):
            t.put(x, 1, z, t.r.choice([n('ember_bloom'), n('ash_fern'), n('ember_crystal') + '|facing=up,waterlogged=false', n('spire_thorn')]))
    for x, z in [(3, 3), (74, 3), (3, 74), (74, 74), (3, 40), (74, 40)]:
        tree2(t, x, 1, z, 7, n('cinderwood_log'), n('cinderwood_leaves'), 2.6, (x + z) % 2 == 0)
    for x, z in [(cx - 24, cz - 24), (cx + 24, cz - 24), (cx - 24, cz + 24), (cx + 24, cz + 24)]:
        t.air(x - 1, 16, z - 1, x + 1, 36, z + 1)
        round_tower(t, x, z, 16, 34, 3.2, SB, 'nether_brick_wall', SS, 12, [EMB, n('ember_crystal') + '|facing=up,waterlogged=false'], CB, Bm.pane)
        retex(t, (x - 5, 16, z - 5, x + 5, 35, z + 5), SB, [(SB, 7), (SS, 2), (CB, 1)])
    for x in range(cx - 14, cx + 15, 7):
        for z in (cz - 15, cz + 15):
            if abs(x - cx) > 4:
                pinnacle(t, x, 25, z, 'nether_brick_wall', [EMB, 'lightning_rod'], 2, SB)
    for x, z in [(10, 3), (66, 74), (3, 20), (74, 58)]:
        t.fill(x, 1, z, x, 9, z, SS); t.fill(x, 10, z, x, 12, z, 'obsidian'); t.put(x, 13, z, n('void_crystal') + '|facing=up,waterlogged=false')
    return t


def ashen_warren():
    Fr = L['frost']
    G = 10
    t = T('ashen_warren', 66, 40, 66, G, 431)
    t.terrain('snow_block', 'packed_ice', 'tuff', 16)
    for x in range(66):
        for z in range(66):
            if t.r.random() < .3:
                t.put(x, G, z, t.r.choice(['packed_ice', 'gravel', 'tuff', 'powder_snow' if False else 'snow_block']))
    cx = cz = 33
    # great den: half-buried dome with a bone and fur interior
    t.dome(cx, G - 6, cz, 15, 'packed_ice', 15, glass=lambda dx, y, dz: 'blue_ice' if (dx * 3 + dz + y) % 7 == 0 else 'tuff' if y < 4 else None)
    t.disk(cx, G - 6, cz, 14, 'polished_tuff')
    for x in range(cx - 13, cx + 14):
        for z in range(cz - 13, cz + 14):
            d = math.hypot(x - cx, z - cz)
            if d < 13 and int(d) % 4 == 0:
                t.put(x, G - 6, z, FROST)
    # ribs of whale-bone
    for i in range(8):
        a = i * math.pi / 4
        for y in range(0, 14):
            rr = 14.3 * math.cos(y / 15 * math.pi / 2)
            x, z = cx + round(math.cos(a) * (rr - .8)), cz + round(math.sin(a) * (rr - .8))
            t.put(x, G - 6 + y, z, 'bone_block')
    t.ring(cx, G - 5, cz, 6, n('fur_block'), 2)
    for i in range(12):
        a = i * math.pi / 6
        t.put(cx + round(math.cos(a) * 9), G - 5, cz + round(math.sin(a) * 9), n('fur_rug') + '|facing=north')
    t.disk(cx, G - 6, cz, 2.5, 'cobblestone')
    t.put(cx, G - 5, cz, 'soul_campfire|lit=true')
    t.fill(cx - 3, G - 5, cz - 12, cx + 3, G - 5, cz - 10, 'tuff_bricks')
    t.put(cx, G - 4, cz - 11, n('velvet_throne') + '|facing=south')
    t.put(cx - 2, G - 4, cz - 11, n('wolf_skull_trophy') + '|facing=south')
    t.put(cx + 2, G - 4, cz - 11, n('wolf_skull_trophy') + '|facing=south')
    t.altar(cx, G - 6, cz + 8, 'tuff_bricks', 'tuff_brick', 'gray', 'tuff_brick_wall')
    for i in range(10):
        a = i * math.pi / 5 + .3
        t.put(cx + round(math.cos(a) * 12), G - 3, cz + round(math.sin(a) * 12), Fr.lantern('north'))
    t.chandelier(cx, G + 7, cz, n('antler_chandelier') + '|facing=north', 4)
    t.chest(cx - 6, G - 5, cz - 9, 'ashen_warren', 'south'); t.chest(cx + 6, G - 5, cz - 9, 'ashen_warren', 'south')
    # entrance ramp (south)
    for i in range(7):
        z = cz + 14 + i
        y = G - 6 + i
        for x in range(cx - 2, cx + 3):
            t.put(x, y, z, stairs('tuff_brick', 'south'))
            t.air(x, y + 1, z, x, G + 4, z)
        t.put(cx - 3, y + 1, z, 'tuff_bricks'); t.put(cx + 3, y + 1, z, 'tuff_bricks')
    t.air(cx - 2, G - 5, cz + 12, cx + 2, G - 1, cz + 14)
    for x in (cx - 4, cx + 4):
        t.fill(x, G + 1, cz + 20, x, G + 6, cz + 20, 'bone_block')
    t.fill(cx - 4, G + 7, cz + 20, cx + 4, G + 7, cz + 20, 'bone_block|axis=x')
    t.put(cx, G + 6, cz + 21, Fr.banner('south')) if False else t.put(cx, G + 6, cz + 21, n('wolf_skull_trophy') + '|facing=south')
    # satellite burrows linked by ice tunnels
    for bx, bz in [(10, 10), (56, 10), (10, 56), (56, 56), (8, 33), (58, 33)]:
        t.dome(bx, G - 4, bz, 5.5, 'packed_ice', 6, glass=lambda dx, y, dz: 'snow_block' if y > 4 else None)
        t.disk(bx, G - 4, bz, 5, 'tuff')
        t.put(bx, G - 3, bz, n('fur_rug') + '|facing=north')
        t.put(bx + 2, G - 3, bz, 'gray_bed|facing=east,part=head'); t.put(bx + 1, G - 3, bz, 'gray_bed|facing=east,part=foot')
        t.put(bx - 2, G - 3, bz, Fr.lantern('east'))
        t.put(bx, G - 3, bz - 3, n('bone_totem') + '|facing=south')
        # tunnel toward the great den
        steps = int(math.hypot(cx - bx, cz - bz))
        for s in range(steps):
            x = round(bx + (cx - bx) * s / steps)
            z = round(bz + (cz - bz) * s / steps)
            if math.hypot(x - cx, z - cz) < 13 or math.hypot(x - bx, z - bz) < 4:
                continue
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    t.put(x + dx, G - 4, z + dz, 'packed_ice')
                    t.put(x + dx, G, z + dz, 'packed_ice') if t.at(x + dx, G, z + dz) in (None, 'snow_block', 'packed_ice', 'gravel', 'tuff') or (x + dx, G, z + dz) in t.skirt else None
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    if abs(dx) + abs(dz) <= 1:
                        t.air(x + dx, G - 3, z + dz, x + dx, G - 2, z + dz)
            if s % 6 == 0:
                t.put(x, G - 1, z, Fr.lantern('north'))
        t.air(bx - 1, G - 3, bz - 1, bx + 1, G - 2, bz + 1)
    # surface: cairns of bone and ash-grey standing stones
    for i in range(10):
        x, z = t.r.randrange(4, 62), t.r.randrange(4, 62)
        if math.hypot(x - cx, z - cz) < 17:
            continue
        h = t.r.randrange(2, 5)
        t.fill(x, G + 1, z, x, G + h, z, t.r.choice(['tuff', 'andesite', 'bone_block']))
        t.put(x, G + h + 1, z, Fr.lantern('north') if i % 2 else 'skeleton_skull|rotation=0')
    t.post(cx, G + 1, cz + 25, 'fang')
    # ---- Gehena materials and a surface camp: rimeslate drum, frostpine lodge and watchtowers
    RB, RS, CB = n('rimeslate_bricks'), n('rimeslate'), n('catacomb_slate_bricks')
    FPL, FPP = n('frostpine_log'), n('frostpine_planks')
    SHROOM = n('frost_lamp_shroom')
    t.trim = n('rimeslate_brick')
    restyle(t, (0, 0, 0, 65, 39, 65), {'tuff_bricks': [(RB, 6), (CB, 3)], 'polished_tuff': [(CB, 5), (n('catacomb_slate'), 2)], 'tuff': [(RS, 3), ('tuff', 1)]},
            {'tuff_brick': n('rimeslate_brick')})
    for (x, z) in t.ring_cells(cx, cz, 16.5):
        if abs(x - cx) <= 3 and z > cz:
            continue
        t.fill(x, G + 1, z, x, G + 2, z, RB if t.r.random() < .8 else RS)
        t.put(x, G + 3, z, slab(n('rimeslate_brick')) if (x + z) % 2 else RB)
        if (x + z) % 9 == 0:
            t.put(x, G + 4, z, SHROOM)
    for (x, z) in t.ring_cells(cx, cz, 17.4):
        if not (abs(x - cx) <= 3 and z > cz):
            dx, dz = x - cx, z - cz
            f = ('west' if dx > 0 else 'east') if abs(dx) >= abs(dz) else ('north' if dz > 0 else 'south')
            t.soft(x, G + 1, z, stairs(n('rimeslate_brick'), f))
    # lodge (north): rimeslate footing, frostpine frame, steep roof with icicles
    lx1, lz1, lx2, lz2 = 21, 1, 45, 9
    t.fill(lx1, G, lz1, lx2, G, lz2, FPP)
    t.walls(lx1, G + 1, lz1, lx2, G + 2, lz2, RB)
    t.walls(lx1, G + 3, lz1, lx2, G + 6, lz2, FPP)
    t.air(lx1 + 1, G + 1, lz1 + 1, lx2 - 1, G + 12, lz2 - 1)
    for x in range(lx1, lx2 + 1, 4):
        for z in (lz1, lz2):
            t.fill(x, G + 1, z, x, G + 6, z, FPL)
            if 0 < x - lx1 < lx2 - lx1:
                t.put(x + 2, G + 4, z, Fr.pane); t.put(x + 2, G + 5, z, Fr.pane)
    for z in (lz1, lz2):
        for x in range(lx1, lx2 + 1):
            t.put(x, G + 6, z, FPL + '|axis=x')
    ring_trim(t, lx1, lz1, lx2, lz2, G + 1, n('rimeslate_brick'), 'bottom')
    t.gable(lx1, lz1, lx2, lz2, G + 7, 'x', n('frostpine'), FPP, 1, 1, FPP, Fr.pane, None, finial=[n('bone_totem') + '|facing=north'])
    for x in range(lx1 - 1, lx2 + 2):
        for z in (lz1 - 2, lz2 + 2):
            if t.r.random() < .5:
                t.soft(x, G + 6, z, n('rime_icicle_vine'))
    t.air(33, G + 1, lz2, 33, G + 2, lz2)
    t.put(32, G + 3, lz2 + 1, Fr.lantern('south')); t.put(34, G + 3, lz2 + 1, Fr.lantern('south'))
    for x in range(lx1 + 2, lx2 - 1, 3):
        t.put(x, G + 1, lz1 + 1, prop('hunting_spoils', 'south') if x % 2 else prop('weapon_rack', 'south'))
        t.put(x, G + 1, lz2 - 2, prop('log_bench', 'north'))
        t.put(x + 1, G + 1, lz2 - 3, n('fur_rug') + '|facing=north')
    for x in range(lx1 + 4, lx2 - 3, 6):
        t.put(x, G + 1, 5, 'campfire|lit=true')
        t.chandelier(x, G + 11, 5, prop('antler_chandelier'), 2)
    t.put(lx2 - 2, G + 1, 5, n('druids_cauldron')); t.put(lx1 + 2, G + 1, 5, prop('hide_drum', 'east'))
    t.chest(lx2 - 2, G + 1, lz1 + 1, 'ashen_warren', 'south')
    # watchtowers of rimeslate with frostpine hoods
    for wx, wz in ((61, 24), (4, 44), (60, 46)):
        t.fill(wx - 2, G + 1, wz - 2, wx + 2, G + 14, wz + 2, RB)
        t.air(wx - 1, G + 1, wz - 1, wx + 1, G + 14, wz + 1)
        t.spiral(t.rect_cells(wx - 1, wz - 1, wx + 1, wz + 1), G + 1, G + 13, n('rimeslate_brick'), RB, 2)
        for y in (G + 5, G + 10):
            for dx, dz in ((2, 0), (-2, 0), (0, 2), (0, -2)):
                t.put(wx + dx, y, wz + dz, 'iron_bars'); t.put(wx + dx, y + 1, wz + dz, 'iron_bars')
        t.air(wx, G + 1, wz + 2, wx, G + 2, wz + 2)
        corbel_ring(t, wx - 2, wz - 2, wx + 2, wz + 2, G + 14, n('rimeslate_brick'), FPP)
        for x, z in [(wx - 3, wz - 3), (wx + 3, wz - 3), (wx - 3, wz + 3), (wx + 3, wz + 3)]:
            t.fill(x, G + 16, z, x, G + 18, z, 'spruce_fence')
        t.hip(wx - 3, wz - 3, wx + 3, wz + 3, G + 19, n('frostpine'), FPP, 1, 0)
        t.put(wx, G + 16, wz, SHROOM)
    # crystals, shrooms, frostpines, frost lichen and a catacomb-slate road to the den
    path(t, [(cx, 65), (cx, cz + 21)], G, 1, [(CB, 4), (n('catacomb_slate'), 2), ('packed_ice', 1)])
    for i in range(18):
        x, z = t.r.randrange(2, 64), t.r.randrange(2, 64)
        if math.hypot(x - cx, z - cz) > 18 and t.at(x, G + 1, z) in (None, 'air'):
            t.put(x, G + 1, z, n('rime_crystal') + '|facing=up,waterlogged=false' if i % 3 else SHROOM)
    for x, z in [(3, 3), (63, 3), (3, 62), (62, 62), (14, 30), (52, 36), (20, 62), (48, 62)]:
        tree2(t, x, G + 1, z, 9, FPL, n('frostpine_leaves'), 2.4)
    scatter(t, 0, 0, 65, 65, G, [n('frost_lichen'), 'snow|layers=1', 'snow|layers=2', n('frost_lichen')], .1, on=('snow_block', 'packed_ice', 'gravel'))
    # inside the great den: hanging icicles and rime crystals between the ribs
    for i in range(24):
        a = t.r.random() * 2 * math.pi
        d = t.r.uniform(3, 12)
        x, z = cx + round(math.cos(a) * d), cz + round(math.sin(a) * d)
        for y in range(G + 8, G - 6, -1):
            if t.at(x, y, z) not in (None, 'air') and t.at(x, y - 1, z) == 'air':
                t.put(x, y - 1, z, n('ice_stalactite') if i % 2 else n('rime_icicle_vine'))
                break
    for i in range(8):
        a = i * math.pi / 4 + .4
        t.put(cx + round(math.cos(a) * 11), G - 5, cz + round(math.sin(a) * 11), n('rime_crystal') + '|facing=up,waterlogged=false')
    return t


def penitent_monastery():
    Dn = L['dawn']
    t = T('penitent_monastery', 74, 64, 74, 0, 441)
    SS, CS, SM = 'sandstone', 'cut_sandstone', 'smooth_sandstone'
    for x in range(74):
        for z in range(74):
            t.put(x, 0, z, t.r.choice(['sand', 'sand', 'sandstone', 'white_concrete_powder', 'sand']))
    # outer wall
    curtain(t, 3, 3, 70, 70, 1, 9, SS, 'sandstone_wall', 3.5, 14, CS, None, 0, None, ('s',), 2)
    # cloister x20..53 z22..55 with arcades
    x1, z1, x2, z2 = 20, 24, 53, 57
    t.fill(x1, 0, z1, x2, 0, z2, SM)
    for x in range(x1 + 6, x2 - 5):
        for z in range(z1 + 6, z2 - 5):
            t.put(x, 0, z, 'grass_block' if (x + z) % 7 else 'gravel')
    for x in range(x1 + 6, x2 - 5):
        t.put(x, 0, (z1 + z2) // 2, 'gravel')
    for z in range(z1 + 6, z2 - 5):
        t.put((x1 + x2) // 2, 0, z, 'gravel')
    t.ring((x1 + x2) // 2, 1, (z1 + z2) // 2, 1.8, 'sandstone_wall', 1)
    t.put((x1 + x2) // 2, 0, (z1 + z2) // 2, 'water')
    t.fill((x1 + x2) // 2, 2, (z1 + z2) // 2 - 3, (x1 + x2) // 2, 5, (z1 + z2) // 2 - 3, 'dark_oak_log')
    t.fill((x1 + x2) // 2 - 1, 4, (z1 + z2) // 2 - 3, (x1 + x2) // 2 + 1, 4, (z1 + z2) // 2 - 3, 'dark_oak_log|axis=x')
    # outer galleries (roofed walks) and arcade columns
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            ring = min(x - x1, x2 - x, z - z1, z2 - z)
            if ring <= 5:
                y = 7 + (5 - ring)
                dists = {'north': z - z1, 'south': z2 - z, 'west': x - x1, 'east': x2 - x}
                o = min(dists, key=dists.get)
                corner = sorted(dists.values())[0] == sorted(dists.values())[1]
                t.put(x, y, z, SM if corner or ring == 0 else stairs('smooth_sandstone', o))
                t.fill(x, 7, z, x, y - 1, z, SM) if ring < 5 else None
                if ring == 5:
                    t.put(x, 6, z, SM)
            if ring == 0:
                t.fill(x, 1, z, x, 6, z, SS)
                t.fill(x, 7, z, x, 13, z, SS)
                t.put(x, 13, z, CS if (x + z) % 2 else 'sandstone_wall')
            if ring == 5 and ((x - x1) % 3 == 0 or (z - z1) % 3 == 0) and ((x - x1) % 3 == 0 and (z - z1) % 3 == 0 or True):
                if (x + z) % 3 == 0:
                    t.fill(x, 1, z, x, 6, z, 'chiseled_sandstone' if False else CS)
                    t.put(x, 1, z, 'chiseled_sandstone')
                else:
                    t.put(x, 6, z, stairs('smooth_sandstone', 'north' if z == z2 - 5 else 'south' if z == z1 + 5 else 'east' if x == x1 + 5 else 'west', 'top'))
    # the church on the north side
    cx1, cz1, cx2, cz2 = 26, 6, 47, 24
    gothic_hall(t, cx1, cz1, cx2, cz2, 1, 13, SS, CS, Dn.pane, 'smooth_sandstone', SM, 'x', 1, SS, SM)
    t.air(35, 1, cz2, 38, 5, cz2)
    for x in range(cx1 + 2, cx2 - 1, 3):
        for z in range(cz1 + 6, cz2 - 1, 2):
            if abs(x - 36.5) > 2:
                t.put(x, 1, z, prop('chapel_pew', 'north'))
    t.fill(31, 1, cz1 + 1, 42, 1, cz1 + 3, SM)
    t.put(36, 2, cz1 + 1, prop('iron_crucifix', 'south'))
    t.put(37, 2, cz1 + 2, prop('sun_lectern', 'south'))
    t.put(34, 2, cz1 + 2, prop('reliquary', 'south')); t.put(39, 2, cz1 + 2, prop('reliquary', 'south'))
    for x in (cx1 + 1, cx2 - 1):
        t.put(x, 2, cz1 + 4, prop('brass_candlestick', 'south'))
    t.put(36, 2, cz2 - 1, prop('holy_water_font', 'north'))
    for x in range(cx1 + 3, cx2 - 2, 6):
        t.chandelier(x, 16, 15, Dn.lantern('north'), 2)
    t.chest(cx1 + 1, 1, cz1 + 1, 'penitent_monastery', 'east')
    # campanile with an open belfry and golden finial
    bx1, bz1 = 49, 8
    t.walls(bx1, 1, bz1, bx1 + 6, 36, bz1 + 6, SS)
    t.air(bx1 + 1, 1, bz1 + 1, bx1 + 5, 36, bz1 + 5)
    t.spiral(t.rect_cells(bx1 + 1, bz1 + 1, bx1 + 5, bz1 + 5), 1, 28, 'sandstone', SS)
    for y in (10, 20, 29):
        t.walls(bx1, y, bz1, bx1 + 6, y, bz1 + 6, CS)
    for y in range(30, 35):
        for u in (2, 3, 4):
            t.put(bx1 + u, y, bz1, 'air'); t.put(bx1 + u, y, bz1 + 6, 'air')
            t.put(bx1, y, bz1 + u, 'air'); t.put(bx1 + 6, y, bz1 + u, 'air')
    t.fill(bx1 + 1, 29, bz1 + 1, bx1 + 5, 29, bz1 + 5, SM)
    t.put(bx1 + 3, 34, bz1 + 3, 'bell|attachment=ceiling,facing=north')
    t.put(bx1 + 3, 35, bz1 + 3, 'iron_chain')
    t.hip(bx1, bz1, bx1 + 6, bz1 + 6, 37, 'smooth_sandstone', SM, 2, 1)
    t.fill(bx1 + 3, 45, bz1 + 3, bx1 + 3, 48, bz1 + 3, 'gold_block')
    t.put(bx1 + 2, 47, bz1 + 3, 'gold_block'); t.put(bx1 + 4, 47, bz1 + 3, 'gold_block')
    t.air(bx1 + 3, 1, bz1 + 6, bx1 + 3, 2, bz1 + 6)
    # flagellant posts and penitent cairns outside the walls
    for x, z in [(10, 30), (10, 44), (63, 30), (63, 44), (12, 62), (61, 62)]:
        t.fill(x, 1, z, x, 4, z, 'dark_oak_log')
        t.put(x - 1, 4, z, 'dark_oak_log|axis=x'); t.put(x + 1, 4, z, 'dark_oak_log|axis=x')
        t.put(x, 1, z + 1, 'iron_chain') if False else t.put(x, 2, z + 1, Dn.lantern('south'))
    for x, z in [(36, 72), (30, 50), (44, 30)]:
        t.post(x, 1, z, 'vesper')
    import monastery_build as MB
    MB.build(t, globals())          # gate road, cells, chapter house, south range, refectory, infirmary, ossuary, bell tower floors

    # ---- Gehena materials: dune-sandstone walls, salt-stone dressings, dune-cypress roofs and cloister timbers
    DB, DS, SB, SA = n('dunesandstone_bricks'), n('dunesandstone'), n('saltstone_bricks'), n('saltstone')
    restyle(t, (0, 1, 0, 73, 63, 73), {'sandstone': [(DB, 60), (DS, 12), ('sandstone', 6), ('cut_sandstone', 3)], 'cut_sandstone': [(SB, 8), (SA, 1)],
                                        'smooth_sandstone': [(SA, 6), (SB, 3)]},
            {'smooth_sandstone': n('dunecypress'), 'sandstone': n('dunesandstone_brick')})
    t.trim = n('saltstone_brick')
    # pinnacles along the church and the curtain, saint statues in the cloister garth
    for x in range(cx1, cx2 + 1, 4):
        for z in (cz1, cz2):
            pinnacle(t, x, 15, z + (-1 if z == cz1 else 1), 'sandstone_wall', [SB, 'lightning_rod'], 1)
    for x, z, f in [(31, 34, 'south'), (42, 34, 'south'), (31, 47, 'north'), (42, 47, 'north')]:
        statue(t, x, 1, z, f, SA, 'chiseled_sandstone', None)
        t.put(x, 5, z, n('dune_candle')) if False else None
    for i in range(16):
        a = i * 2 * math.pi / 16
        x, z = 36 + round(math.cos(a) * 5), 40 + round(math.sin(a) * 5)
        t.put(x, 0, z, SB)
        if i % 4 == 0:
            t.put(x, 1, z, SA); t.put(x, 2, z, candle('yellow', 3, True))
    # dune-cypress avenue, penitent sage and dune candles in the sand, salt crusts
    for x in (31, 41):
        tree2(t, x, 1, 72, 9, n('dunecypress_log'), n('dunecypress_leaves'), 1.6, False, 2)
    for x, z in [(11, 11), (62, 11), (7, 40), (65, 40), (7, 52), (65, 52), (11, 62)]:      # clear of the cells, the south range and the new houses
        tree2(t, x, 1, z, 10, n('dunecypress_log'), n('dunecypress_leaves'), 1.8, False, 2)
    scatter(t, 0, 0, 73, 73, 0, [n('penitent_sage'), n('dune_candle'), n('salt_crust_flower'), 'dead_bush'], .07, on=('sand', 'sandstone', 'white_concrete_powder'))
    overgrow(t, (0, 1, 0, 73, 30, 73), .02, 'vine', 1)
    return t


def sunken_cathedral():
    V, S_ = L['vesper'], L['strigoi']
    t = T('sunken_cathedral', 50, 44, 72, 0, 451)
    for x in range(50):
        for z in range(72):
            t.put(x, 0, z, t.r.choice(['red_sand', 'gravel', 'mud', 'red_sand', 'clay']))
    x1, z1, x2, z2 = 13, 12, 36, 60
    H = 20
    W_ = 'red_nether_bricks'
    t.fill(x1 - 2, 0, z1 - 2, x2 + 2, 0, z2 + 2, V.bricks)
    t.walls(x1, 1, z1, x2, H, z2, W_)
    t.fill(x1 + 1, 1, z1 + 1, x2 - 1, H, z2 - 1, 'water')
    for z in range(z1, z2 + 1, 4):
        for x in (x1, x2):
            t.fill(x, 1, z, x, H + 1, z, V.bricks)
            o = -1 if x == x1 else 1
            for k in (1, 2, 3):
                t.fill(x + o * k, 1, z, x + o * k, H - 3 * k, z, V.bricks)
    for z in range(z1 + 2, z2 - 1, 4):
        for x in (x1, x2):
            t.lancet('z', x, z, 4, 12, V.pane, 1, 'chiseled_nether_bricks', 0)
    t.gable(x1, z1, x2, z2, H + 1, 'z', 'nether_brick', 'nether_bricks', 1, 1, W_, V.glass)
    for x in range(x1 + 1, x2):
        for z in range(z1 + 1, z2):
            y = H + 1
            while t.at(x, y, z) is None and y < H + 16:
                t.put(x, y, z, 'water')
                y += 1
    # front towers, one fallen
    for tx, hh in ((x1 + 2, 34), (x2 - 2, 16)):
        t.walls(tx - 3, 1, z2, tx + 3, hh, z2 + 6, V.bricks)
        t.fill(tx - 2, 1, z2 + 1, tx + 2, hh if hh > 20 else hh - 7, z2 + 5, 'water')
        for y in range(5, hh - 2, 6):
            t.lancet('x', z2 + 6, tx, y, 4, V.pane, 1, 'chiseled_nether_bricks', 0)
        if hh > 20:
            t.hip(tx - 3, z2, tx + 3, z2 + 6, hh + 1, 'nether_brick', 'nether_bricks', 2, 1)
        else:
            ruin(t, tx - 3, hh - 6, z2, tx + 3, hh, z2 + 6, .6)
    # the fallen spire lying across the sea floor
    for i in range(22):
        x, z = 42 - i // 3, 66 - i
        if 0 <= z < 72:
            t.fill(x, 1, z, x + 2, 3, z, V.bricks if i % 3 else 'nether_bricks')
    t.rose('x', z2 + 6, 24, 14, 4.5, 'chiseled_nether_bricks', lambda d, th: V.glass if d > 2.5 else 'red_stained_glass', 'shroomlight')
    t.fill(22, 1, z2, 26, 7, z2 + 6, 'water')
    # interior: drowned pews, a blood font, chandeliers fallen
    for z in range(z1 + 6, z2 - 2, 3):
        for x in list(range(16, 22)) + list(range(27, 33)):
            if t.r.random() < .8:
                t.put(x, 1, z, stairs('crimson', 'south') + ',waterlogged=true')
    t.altar(24, 0, z1 + 4, V.bricks, None, 'red', 'red_nether_brick_wall')
    for (dx, dz) in [(-2, -2), (2, -2), (-2, 2), (2, 2), (0, -2), (0, 2), (-2, 0), (2, 0)]:
        t.put(24 + dx, 1, z1 + 4 + dz, 'sea_pickle|pickles=4,waterlogged=true')
    t.put(24, 2, z1 + 1, n('velvet_throne') + '|facing=south')
    t.fill(22, 1, z1 + 1, 26, 1, z1 + 1, 'shroomlight')
    for z in range(z1 + 8, z2, 8):
        t.put(24, 1, z, n('blood_basin') + '|blood=4,powered=false')
        t.put(20, 1, z, 'sea_lantern'); t.put(28, 1, z, 'sea_lantern')
        t.fill(24, H - 6, z, 24, H, z, 'iron_chain')
        t.put(24, H - 7, z, 'sea_lantern')
    t.chest(x1 + 2, 1, z1 + 2, 'sunken_cathedral', 'east'); t.chest(x2 - 2, 1, z1 + 2, 'sunken_cathedral', 'west')
    t.chest(24, 1, z2 - 2, 'sunken_cathedral', 'north')
    for i in range(70):
        x, z = t.r.randrange(0, 50), t.r.randrange(0, 72)
        if t.at(x, 1, z) is None:
            t.put(x, 1, z, t.r.choice(['seagrass', 'kelp|age=20', 'sea_pickle|pickles=2,waterlogged=true', 'fire_coral_block', 'fire_coral', 'brain_coral_block']))
    for z in range(z1 - 6, z1):
        t.fill(22, 1, z, 26, 1, z, V.bricks) if z % 2 else None
    t.post(24, 1, 8, 'vesper')
    # ---- Gehena materials: blood-coral walls, vein-rock buttresses, a drowned Crimson Gate in the nave
    BC, BR, VB, VR = n('bloodcoral_rock_bricks'), n('bloodcoral_rock'), n('veinrock_bricks'), n('veinrock')
    restyle(t, (0, 1, 0, 49, 43, 71), {'red_nether_bricks': [(BC, 60), (BR, 12), ('red_nether_bricks', 6)], V.bricks: [(VB, 50), (VR, 10), (V.bricks, 10)],
                                        'nether_bricks': [(BC, 3), (VB, 2)]},
            {'nether_brick': n('bloodcoral_rock_brick'), 'crimson': n('thornwood')})
    t.trim = n('veinrock_brick')
    for z in range(z1, z2 + 1, 4):
        for x in (x1, x2):
            o = -1 if x == x1 else 1
            pinnacle(t, x + o * 3, H - 8, z, 'red_nether_brick_wall', [n('vein_crystal') + '|facing=up,waterlogged=true'], 1)
    crimson_gate(t, 23, 2, 36, 'x', True, True, n('veinrock_bricks'), inside='water')
    retex_shapes(t, (0, H, 0, 49, 43, 71), n('bloodcoral_rock_brick'), [(n('bloodcoral_rock_brick'), 6), (n('veinrock_brick'), 3)])
    for cxr, czr, rr in ((20, 26, 4.5), (29, 44, 3.5), (22, 52, 3)):
        for x in range(cxr - 5, cxr + 6):
            for z in range(czr - 5, czr + 6):
                if math.hypot(x - cxr, z - czr) < rr + t.r.random():
                    for y in range(H + 1, 44):
                        if t.at(x, y, z) not in (None, 'water'):
                            t.put(x, y, z, 'water')
    for i in range(30):
        x, z = t.r.randrange(x1, x2 + 1), t.r.randrange(z1, z2 + 1)
        for y in range(43, H, -1):
            k = t.at(x, y, z)
            if k and k != 'water':
                t.put(x, y + 1, z, t.r.choice([n('veinkelp_tuft'), 'fire_coral|waterlogged=true', 'tube_coral|waterlogged=true', n('vein_crystal') + '|facing=up,waterlogged=true']))
                break
    for z in range(30, 43, 2):
        rubble(t, t.r.choice((17, 31)), 1, z, 1.6, [n('profane_obsidian'), 'crying_obsidian', BC, VB, 'obsidian'])
    for i in range(40):
        x, z = t.r.randrange(x1 + 1, x2), t.r.randrange(z1 + 1, z2)
        for y in range(H, 2, -1):
            if t.at(x, y, z) not in (None, 'water', 'air') and t.at(x, y - 1, z) == 'water':
                t.put(x, y - 1, z, n('blood_stalactite'))
                break
    for i in range(80):
        x, z = t.r.randrange(0, 50), t.r.randrange(0, 72)
        if t.at(x, 1, z) in (None, 'water'):
            t.put(x, 1, z, t.r.choice([n('veinkelp_tuft'), n('vein_crystal') + '|facing=up,waterlogged=true', 'tube_coral_fan|waterlogged=true',
                                       'fire_coral|waterlogged=true', 'seagrass', BR]))
    for i in range(10):
        x, z = t.r.randrange(2, 48), t.r.randrange(2, 70)
        if not (x1 <= x <= x2 and z1 <= z <= z2 + 6):
            h = t.r.randint(3, 9)
            for y in range(1, h):
                t.put(x, y, z, 'kelp_plant')
            t.put(x, h, z, 'kelp|age=20')
    return t


def seraph_gate():
    """The Seraph's Gate: a mirror-stone colosseum with a two-storey arcade, tiered seats, broken colossi,
    a throne apse on the north rim and a monumental gatehouse holding a true Crimson Gate."""
    Dn = L['dawn']
    t = T('seraph_gate', 96, 80, 96, 0, 461)
    cx, cz = 48, 44
    MB, MS, IB, IV, SB, SA = n('mirrorstone_bricks'), n('mirrorstone'), n('ivorite_bricks'), n('ivorite'), n('saltstone_bricks'), n('saltstone')
    MBs, IBs, SBs = n('mirrorstone_brick'), n('ivorite_brick'), n('saltstone_brick')
    WISP, PO = n('spiritwisp_block'), n('profane_obsidian')
    WMIX = [(IB, 60), (IV, 8), ('calcite', 6), (MB, 6)]
    t.trim = MBs
    t.jamb = MB
    for x in range(96):
        for z in range(96):
            t.put(x, 0, z, t.r.choices([SA, 'calcite', IV, 'smooth_basalt', 'gravel'], [8, 5, 3, 1, 1])[0])
    # ---- arena floor, tiered seating, colosseum wall
    for x in range(96):
        for z in range(96):
            d = math.hypot(x - cx, z - cz)
            if d <= 20:
                k = 'gold_block' if int(d) in (7, 15) else MB if (x + z) % 5 else MS
                if d < 2:
                    k = 'gold_block'
                t.put(x, 0, z, k)
            elif d <= 31:
                step = int((d - 20.5) / 2) + 1
                for y in range(1, step + 1):
                    t.put(x, y, z, IB if y < step else (SB if (x + z) % 2 else IB))
            elif d <= 34.5:
                t.fill(x, 1, z, x, 6, z, IB)
    for x in range(96):
        for z in range(96):
            d = math.hypot(x - cx, z - cz)
            if 20.5 < d <= 31:
                step = int((d - 20.5) / 2) + 1
                inner = math.hypot(x - cx - (x - cx) / max(d, 1), z - cz - (z - cz) / max(d, 1))
                if int((inner - 20.5) / 2) + 1 < step and t.r.random() < .9:
                    dx, dz = x - cx, z - cz
                    f = ('west' if dx > 0 else 'east') if abs(dx) >= abs(dz) else ('north' if dz > 0 else 'south')
                    t.put(x, step, z, stairs(SBs, f))
    N = 40
    for x in range(96):
        for z in range(96):
            d = math.hypot(x - cx, z - cz)
            if 32 <= d <= 34.5:
                if abs(x - cx) <= 7 and z > cz:
                    continue
                a = (math.atan2(z - cz, x - cx) + math.pi) / (2 * math.pi) * N
                f = a - int(a)
                pier = f < .28 or f > .72
                for y in range(7, 23):
                    k = IB
                    w = abs(f - .5) * 2
                    if not pier and d > 32.8 and d < 34:
                        if 8 <= y <= 13 - int(w * 4):
                            k = 'air'
                        elif 16 <= y <= 19 - int(w * 2):
                            k = Dn.pane if d < 33.4 else 'air'
                    if y in (14, 21):
                        k = MB
                    t.put(x, y, z, k)
                if pier and d > 34:
                    t.put(x, 23, z, 'iron_bars' if int(a) % 2 else MB)
    retex(t, (0, 1, 0, 95, 30, 95), IB, WMIX, moss=[(SA, 2)], ground=1)
    for i in range(N):
        a = i / N * 2 * math.pi - math.pi
        for k, top in ((1, 20), (2, 12), (3, 6)):
            x, z = cx + round(math.cos(a) * (34.5 + k)), cz + round(math.sin(a) * (34.5 + k))
            if not (0 <= x < 96 and 0 <= z < 96) or (abs(x - cx) <= 9 and z > cz):
                continue
            t.fill(x, 1, z, x, top, z, MB)
            dx, dz = x - cx, z - cz
            f = ('west' if dx > 0 else 'east') if abs(dx) >= abs(dz) else ('north' if dz > 0 else 'south')
            t.put(x, top + 1, z, stairs(MBs, f))
        x, z = cx + round(math.cos(a) * 33.2), cz + round(math.sin(a) * 33.2)
        if not (abs(x - cx) <= 7 and z > cz) and i % 2 == 0:
            pinnacle(t, x, 24, z, 'iron_bars', [WISP, 'lightning_rod'], 2, MB)
    for (x, z) in t.ring_cells(cx, cz, 35.4):
        if not (abs(x - cx) <= 7 and z > cz):
            dx, dz = x - cx, z - cz
            f = ('west' if dx > 0 else 'east') if abs(dx) >= abs(dz) else ('north' if dz > 0 else 'south')
            t.soft(x, 13, z, stairs(MBs, f, 'top'))
            t.soft(x, 1, z, stairs(MBs, f))
    # ---- twelve broken colossi with bases, capitals, fallen drums and blood braziers
    for i in range(12):
        a = i * math.pi / 6
        x, z = cx + round(math.cos(a) * 18), cz + round(math.sin(a) * 18)
        h = [18, 9, 14, 22, 6, 17, 11, 20, 8, 15, 12, 19][i]
        for dx in (0, 1):
            for dz in (0, 1):
                t.fill(x + dx, 1, z + dz, x + dx, h, z + dz, 'quartz_pillar')
        for dx, dz, f in [(-1, 0, 'east'), (2, 0, 'west'), (0, -1, 'south'), (1, -1, 'south'), (0, 2, 'north'), (1, 2, 'north'), (-1, 1, 'east'), (2, 1, 'west')]:
            t.put(x + dx, 1, z + dz, stairs(IBs, f))
            if h > 12:
                t.put(x + dx, h, z + dz, stairs(IBs, f, 'top'))
        if h > 12:
            t.fill(x - 1, h + 1, z - 1, x + 2, h + 1, z + 2, 'chiseled_quartz_block')
            t.put(x, h + 2, z, Dn.lantern('north')); t.put(x + 1, h + 2, z + 1, n('blood_brazier'))
        else:
            t.put(x, h + 1, z, n('blood_brazier'))
            ox, oz = round(math.cos(a + .5) * 4), round(math.sin(a + .5) * 4)
            t.fill(x + ox, 1, z + oz, x + ox + 2, 2, z + oz + 1, 'quartz_pillar|axis=x')
    # ---- inlaid star of wisp light and the four rite altars
    for i in range(8):
        a = i * math.pi / 4
        for d in range(3, 15):
            x, z = cx + round(math.cos(a) * d), cz + round(math.sin(a) * d)
            t.put(x, 0, z, MS if d % 4 else WISP)
    for dx, dz in [(0, -12), (12, 0), (-12, 0)]:
        t.altar(cx + dx, 0, cz + dz, MB, MBs, 'white', 'quartz_pillar', 'white_carpet')
    t.altar(cx, 0, cz + 12, MB, MBs, 'yellow', 'quartz_pillar', 'yellow_carpet')
    # ---- angels on the top tier
    for i in range(8):
        a = i * math.pi / 4 + math.pi / 8
        x, z = cx + round(math.cos(a) * 30), cz + round(math.sin(a) * 30)
        if z > cz + 25 and abs(x - cx) < 10:
            continue
        top = 6
        t.fill(x, top, z, x, top + 2, z, MB)
        t.fill(x, top + 3, z, x, top + 6, z, 'white_concrete')
        t.put(x, top + 7, z, 'calcite'); t.put(x, top + 8, z, 'gold_block')
        tx, tz = -math.sin(a), math.cos(a)
        for s_ in range(1, 6):
            for k in range(0, 6 - s_):
                for sg in (-1, 1):
                    t.put(x + round(tx * s_ * sg), top + 3 + k + s_ // 2, z + round(tz * s_ * sg), 'white_wool' if k else 'calcite')
    # ---- the gatehouse: two stair towers, a vaulted gate passage with the Crimson Gate and a portcullis, and a bridge of rooms (tools/seraph_gatehouse.py)
    gz1, gz2 = 75, 82
    import seraph_gatehouse as SGH
    SGH.build(t, globals())
    for z in range(cz + 20, 96):
        for x in range(cx - 4, cx + 5):
            if z < gz1 or z > gz2:
                t.put(x, 0, z, 'gold_block' if x == cx else MB if abs(x - cx) < 4 else IB)
                for y in range(1, 12):
                    if t.at(x, y, z) and not (z > gz2):
                        t.put(x, y, z, 'air')
        if z % 4 == 0 and z > gz2:
            for x in (cx - 5, cx + 5):
                t.fill(x, 1, z, x, 3, z, 'quartz_pillar')
                t.put(x, 4, z, Dn.lantern('north'))
    # ---- the throne apse on the north rim
    t.fill(cx - 7, 1, cz - 37, cx + 7, 9, cz - 30, MB)
    retex(t, (cx - 7, 1, cz - 37, cx + 7, 9, cz - 30), MB, [(MB, 6), (IB, 3), ('chiseled_quartz_block', 1)])
    t.fill(cx - 4, 10, cz - 35, cx + 4, 10, cz - 30, 'gold_block')
    t.air(cx - 3, 11, cz - 36, cx + 3, 19, cz - 30)          # the apse is a room: the colosseum's arcade wall ran straight through it
    t.put(cx, 11, cz - 34, prop('velvet_throne', 'south'))
    for x in (cx - 4, cx + 4):
        for z in (cz - 35, cz - 30):
            t.fill(x, 11, z, x, 19, z, 'quartz_pillar')
            t.put(x, 20, z, n('blood_brazier'))
    t.fill(cx - 5, 20, cz - 36, cx + 5, 20, cz - 29, 'gold_block')
    t.hip(cx - 4, cz - 35, cx + 4, cz - 30, 21, MBs, MB, 1, 1)
    for dx in range(-7, 8):
        for dy in range(-7, 8):
            if 6.2 < math.hypot(dx, dy) < 7.3:
                t.put(cx + dx, 30 + dy, cz - 37, 'gold_block')
            elif math.hypot(dx, dy) < 1.2:
                t.put(cx + dx, 30 + dy, cz - 37, WISP)
    t.fill(cx, 11, cz - 37, cx, 29, cz - 37, 'gold_block')
    t.chest(cx - 3, 11, cz - 34, 'seraph_gate', 'south'); t.chest(cx + 3, 11, cz - 34, 'seraph_gate', 'south')
    t.put(cx, 11, cz - 31, n('pact_altar'))
    for dx, dz in [(-2, 0), (2, 0), (-1, 1), (1, 1)]:
        t.put(cx + dx, 11, cz - 31 + dz, candle('white', 3, False))
    for i in range(9):
        for x in range(cx - 2, cx + 3):
            t.put(x, i + 1, cz - 21 - i, stairs(MBs, 'south'))
            t.air(x, i + 2, cz - 21 - i, x, i + 5, cz - 21 - i)
        for x in (cx - 3, cx + 3):
            t.put(x, i + 2, cz - 21 - i, 'iron_bars' if i % 2 else MB)
    t.lair(cx, 1, cz, 0)
    # ---- the wastes: bonewood trees, pale crystals, bone reeds
    for i in range(36):
        x, z = t.r.randrange(2, 94), t.r.randrange(2, 94)
        if math.hypot(x - cx, z - cz) > 38 and t.at(x, 1, z) in (None, 'air'):
            t.put(x, 1, z, t.r.choice([n('pale_crystal') + '|facing=up,waterlogged=false', n('pale_thistle'), n('bone_reed'), n('salt_crust_flower')]))
    for x, z in [(5, 5), (90, 5), (5, 90), (90, 90), (6, 48), (89, 40), (30, 92), (66, 92)]:
        tree2(t, x, 1, z, 9, n('bonewood_log'), n('bonewood_leaves'), 2.4, (x + z) % 3 == 0)
    return t


GEH = lambda *ids: [n(i) for i in ids]
ALLG = GEH('thornlands', 'weeping_grove', 'sanguine_sea', 'vein_caverns', 'ivory_wastes', 'hollow_deeps', 'mirror_lakes', 'ember_fen',
           'obsidian_spires', 'glacier_of_sorrow', 'frozen_catacombs', 'salt_of_ashes', 'penitent_dunes')
reg(thorn_court, 'gehena', GEH('thornlands', 'weeping_grove'), 'beard_box', 16, 9, 71148, cuts=(4, 12, 24))
reg(ivory_keep, 'gehena', GEH('ivory_wastes', 'mirror_lakes'), 'beard_box', 16, 9, 71148, cuts=(3, 26, 44))
reg(cinder_palace, 'gehena', GEH('ember_fen', 'obsidian_spires'), 'beard_box', 16, 9, 71148, cuts=(10, 27, 36))
reg(ashen_warren, 'gehena', GEH('glacier_of_sorrow', 'frozen_catacombs'), 'none', 22, 9, 30340004, cuts=(6, 12))
reg(penitent_monastery, 'gehena', GEH('salt_of_ashes', 'penitent_dunes'), 'beard_box', 22, 9, 30340005, cuts=(4, 9, 32))
reg(sunken_cathedral, 'gehena', GEH('sanguine_sea'), 'beard_box', 24, 10, 30340006, heightmap='OCEAN_FLOOR_WG', cuts=(3, 12))
reg(seraph_gate, 'gehena', ALLG, 'beard_box', 44, 20, 30340007, cuts=(2, 14, 30))
for _k in ('thorn_court', 'ivory_keep', 'cinder_palace'):
    REG[_k]['keep_set'] = True


# ================================================================ BJORNHEIM: longships
# ================================================================ BJORNHEIM: longships
def bj_blk(name, fallback):
    """The bjorn kit block when the decor generators have made it, else a vanilla stand-in."""
    return n('bjorn_' + name) if A.blockstate('noctis:bjorn_' + name) else fallback


class ShipMap:
    """Maps ship coordinates (u along the keel from the bow, j across, y up) to template cells."""

    def __init__(s, x0, z0, axis, flip):
        s.x0, s.z0, s.axis, s.flip = x0, z0, axis, flip

    def __call__(s, u, j, y):
        u = -u if s.flip else u
        return (s.x0 + u, y, s.z0 + j) if s.axis == 'x' else (s.x0 + j, y, s.z0 + u)

    def face(s, sign):
        """Compass facing of the along-ship direction `sign` (+1 toward the stern)."""
        sign = -sign if s.flip else sign
        return ('east' if sign > 0 else 'west') if s.axis == 'x' else ('south' if sign > 0 else 'north')

    def across(s):
        return 'z' if s.axis == 'x' else 'x'


def ship_head(t, M, u, y, out, tail=False):
    """The carved dragon head of a bow (looking `out`, -1 at the bow) or the curled tail of a stern post, standing on y."""
    toward = M.face(-out)
    away = M.face(out)
    if tail:
        t.put(*M(u + out, 0, y), stairs('dark_oak', toward, 'bottom'))
        t.put(*M(u + out, 0, y + 1), stairs('dark_oak', toward, 'top'))
        t.put(*M(u, 0, y), stairs('dark_oak', away, 'top'))
        t.put(*M(u, 0, y + 1), 'dark_oak_slab|type=bottom')
        return
    t.put(*M(u, 0, y), 'dark_oak_planks')
    t.put(*M(u + out, 0, y), stairs('dark_oak', toward, 'top'))                     # brow
    t.put(*M(u + 2 * out, 0, y), stairs('dark_oak', away, 'bottom'))                # snout tip curling up
    t.put(*M(u + out, 0, y - 1), 'dark_oak_slab|type=top')                          # lower jaw
    t.put(*M(u, 0, y + 1), stairs('dark_oak', toward, 'bottom'))                    # crest
    t.put(*M(u + out, 1, y), 'copper_block')
    t.put(*M(u + out, -1, y), 'copper_block')


def longship(t, x0, y0, z0, L=33, B=9, axis='x', wreck=0.0, mast=True, sail=True, shields=True, cargo=True, pitch=0, flip=False, rng=None):
    """A clinker-built drakkar of length L and beam B. The keel runs along `axis` from (x0, z0) with the bow at u = 0 and its
    lowest point at y0; `wreck` (0..1) breaks planks, mast and sail; `pitch` raises the bow by that many blocks (a beached ship).
    Returns {'deck': y, 'chests': [(x, y, z)], 'bow': (x, z), 'stern': (x, z), 'mast': (x, z)}."""
    r = rng or t.r
    hb = B // 2
    mid = (L - 1) / 2
    M = ShipMap(x0, z0, axis, flip)
    PL = ('spruce_planks', 'dark_oak_planks')
    cross = M.across()

    def wid(u):                      # half beam: full amidships, pinched to nothing at stem and stern
        return hb * max(0.0, 1 - (abs(u - mid) / mid) ** 2.3) ** .62

    def sheer(u):                    # the gunwale sweeps up toward the ends
        return round(((abs(u - mid) / mid) ** 2.4) * 5)

    def lift(u):                     # the keel rises toward the ends and with the pitch of a beached hull
        return round(((abs(u - mid) / mid) ** 3) * 4) + round(pitch * (1 - u / (L - 1)))

    def gun(u):
        return y0 + lift(u) + 5 + sheer(u)

    def bot(u, j, w):                # hull bottom at offset j: the bilge turns up toward the side
        return y0 + lift(u) + int((abs(j) / max(w, 1)) ** 2 * 3.6 + .4)

    for u in range(L):
        w = round(wid(u))
        for j in range(-w, w + 1):
            aj = abs(j)
            b = bot(u, j, w)
            top = gun(u) if aj == w else bot(u, j + (1 if j >= 0 else -1), w)
            for y in range(b, max(top, b) + 1):
                if wreck and y > y0 + lift(u) + 1 and r.random() < wreck * (.5 if aj == w else .12):
                    continue
                t.put(*M(u, j, y), PL[(y + u // 3) % 2])
            if aj == w:
                t.put(*M(u, j, gun(u)), 'stripped_dark_oak_log|axis=' + axis)
        for j in range(-w + 2, w - 1):                 # floorboards
            if wreck < .9:
                t.put(*M(u, j, bot(u, j, w) + 1), 'spruce_slab|type=bottom')
        t.put(*M(u, 0, y0 + lift(u) - 1), 'dark_oak_log|axis=' + axis)       # keel
    for u, out, tail in ((0, -1, False), (L - 1, 1, True)):
        for y in range(y0 + lift(u), gun(u) + 3):
            t.put(*M(u, 0, y), 'dark_oak_log|axis=y')
        if not (wreck and tail and r.random() < .5):
            ship_head(t, M, u, gun(u) + 3, out, tail)
    for u in range(4, L - 3, 3):                      # thwarts
        w = round(wid(u))
        for j in range(-w + 1, w):
            if not (wreck and r.random() < wreck * .4):
                t.put(*M(u, j, bot(u, j, w) + 2), 'spruce_slab|type=top')
    if shields:                                       # round shields on the strakes below the rail
        crest, alt = bj_blk('crest', 'lapis_block'), bj_blk('inlay', 'blue_terracotta')
        for u in range(5, L - 4, 2):
            w = round(wid(u))
            for side in (-1, 1):
                if not (wreck and r.random() < wreck * .45):
                    t.put(*M(u, side * (w + 1), gun(u) - 1), crest if (u // 2) % 2 else alt)
    # mast, yard and a woad-and-white sail amidships
    mu = round(L * .42)
    mb = bot(mu, 0, round(wid(mu)))
    info = {'deck': y0 + 1, 'chests': [], 'bow': M(0, 0, y0)[0::2], 'stern': M(L - 1, 0, y0)[0::2], 'mast': M(mu, 0, y0)[0::2]}
    if mast:
        t.put(*M(mu, 0, mb + 1), 'dark_oak_log|axis=y')
        height = 15 if not wreck else int(5 + 5 * (1 - wreck))
        for y in range(mb + 2, mb + 2 + height):
            t.put(*M(mu, 0, y), 'spruce_log|axis=y')
        top = mb + 2 + height
        if wreck:                                     # a splintered stump; the yard and a rag of sail lie across the thwarts
            t.put(*M(mu, 0, top), 'spruce_fence')
            for k in range(-hb + 1, hb):
                t.put(*M(mu + 2, k, mb + 3 + (k + hb) // 3), 'spruce_log|axis=' + cross)
                if sail and abs(k) < 3:
                    t.put(*M(mu + 2, k, mb + 4 + (k + hb) // 3), r.choice(['white_wool', 'blue_wool', 'white_wool']))
        else:
            yard = top - 2
            for k in range(-hb - 1, hb + 2):
                t.put(*M(mu, k, yard), 'spruce_log|axis=' + cross)
            if sail:
                for k in range(-hb, hb + 1):
                    for y in range(yard - 8, yard):
                        t.put(*M(mu, k, y), 'blue_wool' if abs(k) % 3 == 0 else 'white_wool')
            t.put(*M(mu, 0, top), 'spruce_fence')
            t.put(*M(mu, 0, top + 1), 'lightning_rod')
    if cargo:                                         # barrels, a chest aft of the mast, a bale and a stern lantern
        a = round(L * .62)
        w = round(wid(a))
        for j in (-w + 1, w - 1):
            t.put(*M(a, j, bot(a, j, w) + 1), st('barrel', facing='up'))
            t.put(*M(a + 1, j, bot(a + 1, j, w) + 1), st('barrel', facing='up'))
        info['chests'].append(M(a + 3, 0, bot(a + 3, 0, round(wid(a + 3))) + 1))
        t.put(*M(a + 5, 0, bot(a + 5, 0, round(wid(a + 5))) + 1), 'hay_block')
    return info


def bjorn_longship():
    """A drakkar run aground on a shingle bank: clinker hull, dragon stem, broken mast and sail, shields on the rail, a chest in the
    hold, drowned crew in spawners and a raider camp on the shore. Placed on the sea or river bed (OCEAN_FLOOR_WG), no foundation."""
    G = 6
    t = T('bjorn_longship', 46, 34, 26, G, 77)
    r = t.r
    cx, cz = 21, 13
    for x in range(46):                                   # the bank the keel rests on: sand and gravel, shoaling out
        for z in range(26):
            d = ((x - cx) / 21) ** 2 + ((z - cz) / 11.5) ** 2
            if d >= 1:
                continue
            top = G + int(round((1 - d) * 3.4))
            for y in range(G - 1, top + 1):
                t.put(x, y, z, 'gravel' if r.random() < .22 else 'sand' if y >= top - 1 else 'coarse_dirt' if r.random() < .15 else 'sand')
    info = longship(t, 5, G + 2, cz, 33, 9, 'x', .42, True, True, True, True, 2, False)
    ch = info['chests'][0]
    t.chest(ch[0], ch[1], ch[2], 'bjorn_longship', 'north')
    for dx, dz, mob in ((-6, 2, 'drowned_sailor'), (4, -2, 'drowned_sailor')):
        x, z = info['mast'][0] + dx, cz + dz
        y = G + 5
        while t.at(x, y, z) not in (None, 'air') and y < G + 12:
            y += 1
        t.put(x, y, z, 'spawner')
        t.tiles[(x, y, z)] = Compound(id=String('minecraft:mob_spawner'), SpawnData=Compound(entity=Compound(id=String(n(mob)))),
                                      Delay=Short(20), MinSpawnDelay=Short(300), MaxSpawnDelay=Short(700), SpawnCount=Short(2),
                                      MaxNearbyEntities=Short(4), RequiredPlayerRange=Short(14), SpawnRange=Short(4))
    # the raiders' camp on the landward side: fire, log benches, a pelt, barrels, one guard
    fx, fz = 17, 22
    t.put(fx, G + 2, fz, 'campfire|lit=true,signal_fire=false')
    for dx, dz, f in ((-2, 0, 'east'), (2, 0, 'west'), (0, 2, 'north')):
        t.soft(fx + dx, G + 2, fz + dz, prop('log_bench', f))
    t.soft(fx + 1, G + 2, fz - 2, prop('fur_rug', 'north'))
    t.put(fx + 3, G + 2, fz - 1, st('barrel', facing='up'))
    t.put(fx + 4, G + 2, fz - 1, st('barrel', facing='up'))
    t.post(fx, G + 2, fz - 1, 'fang')
    # shields and wreckage on the sand, an oar stuck upright
    crest = bj_blk('crest', 'lapis_block')
    for _ in range(6):
        x, z = r.randrange(6, 38), r.choice([r.randrange(2, 6), r.randrange(21, 24)])
        if t.at(x, G + 1, z) in (None, 'air') and t.at(x, G, z) not in (None, 'air'):
            t.put(x, G + 1, z, r.choice([crest, 'spruce_slab|type=bottom', 'dark_oak_stairs|facing=north,half=bottom', 'barrel|facing=up', 'spruce_fence']))
    for k in range(3):
        t.put(30 + k * 3, G + 2, 20, 'spruce_fence')
        t.put(30 + k * 3, G + 3, 20, 'spruce_slab|type=bottom')
    import camp_sites as CS            # boarding gangway, hold dressing, spawner bases (round 8)
    CS.longship(t, globals(), info, cz)
    return t


reg(bjorn_longship, 'overworld', ['minecraft:beach', 'minecraft:snowy_beach', 'minecraft:stony_shore', 'minecraft:cold_ocean', 'minecraft:frozen_ocean',
                                  'minecraft:deep_cold_ocean', 'minecraft:deep_frozen_ocean', 'minecraft:river', 'minecraft:frozen_river'],
    'none', 38, 14, 30310020, heightmap='OCEAN_FLOOR_WG', cuts=(10, 14))
REG['bjorn_longship']['avoid_giants'] = 6



# ================================================================ gore pass (blocks from br.noctis.Gore / tools/gore.py)
# Trophies, remains, blood and working fires laid over finished templates. The same kit dresses the
# templates built here (hook in main) and, through tools/gore_dressing.py, the checked-in NBT of the
# four 0.2 landmarks and the seven Gehena templates, which are post-processed by other tools and must
# not be rebuilt. It only fills free cells (air, absent, grass, ferns, snow layers, Gehena plants),
# keeps clear of doors, chests, spawners and lair markers, and is deterministic for a given template.
GORE_IDS = ('werewolf_head_pike', 'vampire_head_pike', 'ghoul_head_pike', 'hunter_head_pike', 'skull_pike', 'sharpened_stake',
            'stake_bundle', 'slumped_skeleton', 'chained_skeleton', 'bone_pile', 'ribcage', 'gibbet_cage', 'meat_hook',
            'spilled_blood', 'blood_pool', 'blood_drip', 'bloodied_altar', 'pyre', 'bone_campfire', 'bloodfire_brazier',
            'moonfire_brazier', 'hunter_brazier')
GORE_SOFT = {'short_grass', 'fern', 'dead_bush', 'tall_grass', 'large_fern', 'poppy', 'dandelion', 'cornflower', 'azure_bluet',
             'crimson_fern', 'thorn_bramble', 'mourning_lily', 'gravecap', 'bone_reed', 'pale_thistle', 'ember_bloom', 'ash_fern',
             'spire_thorn', 'frost_lichen', 'salt_crust_flower', 'penitent_sage', 'dune_candle', 'mourning_grass', 'nether_sprouts',
             'crimson_roots', 'warped_roots'}
# Per structure: pikes at the approach (ids cycle), braziers flanking it, then counts of each set piece.
GORE_PLAN = {
    # hunters: werewolf and vampire heads at the gates, a lit pyre in the square, gibbets, trophy walls
    'hunter_village': dict(avenue=(32, 3, 'south', 'north'), pikes=['werewolf_head_pike', 'vampire_head_pike'], gate=10, brazier='hunter_brazier', pyre=1, gibbet=3,
                           trophy=6, rack=1, stakes=6, splatter=8),
    'dawn_chapel': dict(pikes=['werewolf_head_pike', 'vampire_head_pike'], gate=6, brazier='hunter_brazier', pyre=1, gibbet=2, trophy=4, stakes=4, splatter=4),
    'gunwarden_watchtower': dict(pikes=['werewolf_head_pike', 'vampire_head_pike', 'ghoul_head_pike'], gate=6, brazier='hunter_brazier',
                                 gibbet=1, trophy=3, stakes=8, splatter=3),
    'arcanum_observatory': dict(pikes=['vampire_head_pike', 'ghoul_head_pike'], gate=4, brazier='hunter_brazier', trophy=2, splatter=2),
    'nightblade_hideout': dict(pikes=['vampire_head_pike', 'werewolf_head_pike'], gate=4, gibbet=1, trophy=3, inner_blood=5, chained=2),
    'witchfinder_pyre': dict(pikes=['vampire_head_pike', 'werewolf_head_pike', 'skull_pike'], ring=10, pyre=3, gibbet=2, stakes=6,
                             splatter=8, bones=4),
    'hunters_last_stand': dict(pikes=['werewolf_head_pike', 'vampire_head_pike'], ring=5, pyre=1, stakes=6, bones=3, splatter=5),
    # vampires: blood pools, chained skeletons, meat hooks, hunter heads on pikes, blood braziers
    'vesper_manor': dict(pikes=['hunter_head_pike'], gate=4, brazier='bloodfire_brazier', inner_blood=10, chained=4, hooks=3, altar=1),
    'strigoi_crypt': dict(pikes=['hunter_head_pike', 'skull_pike'], gate=4, brazier='bloodfire_brazier', inner_blood=10, chained=5, hooks=3,
                          slumped=3, bones=4),
    'lilin_spire': dict(pikes=['hunter_head_pike'], gate=2, brazier='bloodfire_brazier', inner_blood=4, chained=2, altar=1),
    'draugr_barrow': dict(pikes=['hunter_head_pike', 'skull_pike'], gate=4, brazier='bloodfire_brazier', inner_blood=6, chained=3,
                          slumped=3, bones=4, ribcage=1),
    'blood_cathedral': dict(pikes=['hunter_head_pike'], gate=6, brazier='bloodfire_brazier', inner_blood=10, chained=4, hooks=2, altar=1),
    'vesper_city': dict(avenue=(32, 3, 'south', 'north'), pikes=['hunter_head_pike'], gate=8, brazier='bloodfire_brazier', inner_blood=12, chained=4, hooks=4, gibbet=2,
                        splatter=6),
    'vesper_blood_shrine': dict(pikes=['hunter_head_pike'], ring=4, brazier='bloodfire_brazier', splatter=5, chained=1),
    # werewolves: bone piles, carcasses on hooks, hunter heads on pikes, bone campfires
    'frost_longhouse': dict(pikes=['hunter_head_pike'], gate=4, brazier='moonfire_brazier', campfire=2, rack=2, bones=6, splatter=4),
    'moonhowl_circle': dict(pikes=['hunter_head_pike', 'skull_pike'], ring=6, campfire=1, bones=5, ribcage=1, splatter=3),
    'bloodmaw_camp': dict(pikes=['hunter_head_pike', 'vampire_head_pike', 'skull_pike'], ring=10, campfire=3, rack=3, bones=10, ribcage=2,
                          splatter=10, stakes=4),
    'thornhide_grove': dict(pikes=['hunter_head_pike', 'skull_pike'], ring=6, campfire=2, rack=1, bones=6, ribcage=1, splatter=3),
    'fang_hold': dict(avenue=(32, 3, 'south', 'north'), pikes=['hunter_head_pike', 'vampire_head_pike'], gate=8, brazier='moonfire_brazier', campfire=3, rack=3, bones=10,
                      ribcage=1, splatter=6),
    # Gehena: remains and blood
    'thorn_court': dict(slumped=6, bones=10, ribcage=2, splatter=14, inner_blood=8, chained=4, pikes=['skull_pike'], ring=6),
    'ivory_keep': dict(slumped=5, bones=12, ribcage=3, splatter=6, inner_blood=4, chained=3),
    'cinder_palace': dict(slumped=5, bones=8, ribcage=2, splatter=10, inner_blood=8, chained=4, hooks=2),
    'ashen_warren': dict(slumped=6, bones=14, ribcage=3, splatter=8, inner_blood=6, rack=2, campfire=2),
    'penitent_monastery': dict(slumped=6, bones=8, splatter=6, inner_blood=6, chained=5, gibbet=2, pyre=1),
    'sunken_cathedral': dict(slumped=4, bones=6, ribcage=1, splatter=6, inner_blood=6, chained=3),
    'seraph_gate': dict(slumped=5, bones=8, ribcage=2, splatter=8, pikes=['skull_pike', 'vampire_head_pike', 'werewolf_head_pike'], ring=6),
}


def _gname(k):
    n_ = k.split('|')[0]
    return n_[10:] if n_.startswith('minecraft:') else n_


class Gore:
    """Placement state for one template: ground level, footprint, keep-out cells and a seeded RNG."""

    def __init__(s, t, seed):
        s.t = t
        s.r = random.Random(seed)
        s.placed = []
        s.keep = set()
        built = [(x, z) for (x, y, z), k in t.b.items() if y > t.G and k not in ('air', 'cave_air') and (x, y, z) not in t.skirt]
        if built:
            s.x1, s.x2 = min(p[0] for p in built), max(p[0] for p in built)
            s.z1, s.z2 = min(p[1] for p in built), max(p[1] for p in built)
        else:
            s.x1, s.x2, s.z1, s.z2 = 0, t.sx - 1, 0, t.sz - 1
        s.cx, s.cz = (s.x1 + s.x2) // 2, (s.z1 + s.z2) // 2
        for (x, y, z), k in t.b.items():
            nm = _gname(k)
            if any(w in nm for w in ('chest', 'barrel', 'spawner', '_door', 'bell', 'lectern', 'bed', 'trapdoor', 'ladder', 'jigsaw')):
                for dx in (-1, 0, 1):
                    for dz in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            s.keep.add((x + dx, y + dy, z + dz))
        for kind, x, y, z in getattr(t, 'lairs', []):
            for dx in range(-3, 4):
                for dz in range(-3, 4):
                    for dy in range(0, 4):
                        s.keep.add((x + dx, y + dy, z + dz))
        s.doors = sorted({(x, y, z) for (x, y, z), k in t.b.items() if '_door|' in k and 'half=lower' in k and abs(y - t.G - 1) <= 2})

    # ---- cell tests
    def free(s, x, y, z):
        t = s.t
        if not t.ok(x, y, z) or (x, y, z) in s.keep:
            return False
        k = t.at(x, y, z)
        if k is None or k in ('air', 'cave_air'):
            return True
        nm = _gname(k)
        return nm in GORE_SOFT or nm.split(':')[-1] in GORE_SOFT or (nm == 'snow' and 'layers=1' in k)

    def solid(s, x, y, z):
        k = s.t.at(x, y, z)
        return bool(k) and k not in ('air', 'cave_air') and full_cube(k)

    def floor(s, x, y, z, h=2):
        return s.solid(x, y - 1, z) and all(s.free(x, y + i, z) for i in range(h))

    def sky(s, x, y, z):
        return all(s.t.at(x, yy, z) in (None, 'air', 'cave_air') or s.free(x, yy, z) for yy in range(y, s.t.sy))

    def roofed(s, x, y, z, h=8):
        return any(s.solid(x, yy, z) for yy in range(y + 1, min(s.t.sy, y + h)))

    def outdoor(s, x, y, z, h=2):
        """Free cell on thick ground at the template's ground level, open to the sky."""
        G = s.t.G
        return G + 1 <= y <= G + 2 and s.floor(x, y, z, h) and (y - 1 <= 0 or s.solid(x, y - 2, z)) and s.sky(x, y, z)

    def ground(s, x, z, h=2):
        """Outdoor floor near the template's ground level in a column."""
        G = s.t.G
        for y in (G + 1, G + 2):
            if s.outdoor(x, y, z, h):
                return y
        return None

    def clear(s, x, y, z, r=1, h=2):
        return all(s.floor(x + dx, y, z + dz, h) for dx in range(-r, r + 1) for dz in range(-r, r + 1))

    def near_placed(s, x, z, d):
        return any(abs(x - a) <= d and abs(z - b) <= d for a, _, b, _ in s.placed)

    def put(s, x, y, z, k, what=''):
        s.t.put(x, y, z, k)
        s.placed.append((x, y, z, what or k))
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                s.keep.add((x + dx, y, z + dz))

    def facing_out(s, x, z):
        dx, dz = x - s.cx, z - s.cz
        if abs(dx) >= abs(dz):
            return 'east' if dx > 0 else 'west'
        return 'south' if dz > 0 else 'north'

    # ---- set pieces
    def entrance(s):
        """The main door: the lowest door farthest from the footprint centre, and its outward direction."""
        if not s.doors:
            return None
        x, y, z = max(s.doors, key=lambda p: (-(p[1]), abs(p[0] - s.cx) + abs(p[2] - s.cz)))
        out = s.facing_out(x, z)
        return x, y, z, out

    def gate(s, ids, count, brazier=None, avenue=None):
        """Two rows of pikes along the approach to the main door, braziers at its mouth. avenue
        (x, z, walk, face) overrides the door search: rows run from (x, z) in direction walk and the
        heads look toward face."""
        if avenue:
            x0, z0, walk, out = avenue
            ox, oz = DIRS[walk]
        else:
            e = s.entrance()
            if e is None:
                return s.ring(ids, count)
            x0, y0, z0, out = e
            ox, oz = DIRS[out]
        lx, lz = -oz, ox
        first = 1 if avenue else 4
        k = 0
        if brazier:
            for side in (-1, 1):
                for step in (2, 3):
                    x, z = x0 + ox * step + lx * side * 2, z0 + oz * step + lz * side * 2
                    y = s.ground(x, z, 1)
                    if y is not None and s.sky(x, y, z):
                        s.put(x, y, z, st(n_(brazier), lit='true'), 'brazier')
                        break
        for step in range(first, first + 3 * count, 3):
            for side in (-1, 1):
                if k >= count:
                    return
                for lat in (2, 3, 4):
                    x, z = x0 + ox * step + lx * side * lat, z0 + oz * step + lz * side * lat
                    y = s.ground(x, z, 2)
                    if y is not None and s.sky(x, y, z):
                        s.put(x, y, z, st(n_(ids[k % len(ids)]), facing=out), 'pike')
                        k += 1
                        break
        if k < count:
            s.ring(ids[k % len(ids):] + ids[:k % len(ids)], count - k)

    def ring(s, ids, count):
        """Pikes round the camp, facing outward, at the edge of the built area."""
        k = 0
        rx, rz = max(4, (s.x2 - s.x1) // 2 + 1), max(4, (s.z2 - s.z1) // 2 + 1)
        start = s.r.random() * math.tau
        for i in range(count * 4):
            if k >= count:
                break
            a = start + i * math.tau / (count * 2)
            for grow in (0, -1, -2, 1, -3, 2, -4):
                x = s.cx + round(math.cos(a) * (rx + grow))
                z = s.cz + round(math.sin(a) * (rz + grow))
                y = s.ground(x, z, 2)
                if y is not None and not s.near_placed(x, z, 2):
                    s.put(x, y, z, st(n_(ids[k % len(ids)]), facing=s.facing_out(x, z)), 'pike')
                    k += 1
                    break

    def spots(s, test, n, spread=3, near_centre=False):
        """Up to n floor cells passing test(x, y, z), spread apart, nearest the centre or random."""
        cells = []
        for x in range(1, s.t.sx - 1):
            for z in range(1, s.t.sz - 1):
                for y in range(1, s.t.sy - 2):
                    if s.floor(x, y, z, 1) and test(x, y, z):
                        cells.append((x, y, z))
        if near_centre:
            cells.sort(key=lambda p: (abs(p[0] - s.cx) + abs(p[2] - s.cz), p))
        else:
            s.r.shuffle(cells)
        out = []
        for x, y, z in cells:
            if len(out) >= n:
                break
            if s.near_placed(x, z, spread) or not s.floor(x, y, z, 1):
                continue
            out.append((x, y, z))
            s.placed.append((x, y, z, '?'))
        for p in out:
            s.placed.remove(p + ('?',))
        return out

    def pyre(s, n):
        G = s.t.G
        for x, y, z in s.spots(lambda x, y, z: s.outdoor(x, y, z, 3) and s.clear(x, y, z, 1, 3), n, 6, True):
            s.put(x, y, z, st(n_('pyre'), half='lower', lit='true'), 'pyre')
            s.put(x, y + 1, z, st(n_('pyre'), half='upper', lit='true'), 'pyre')
            for dx, dz in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                if s.r.random() < .5 and s.free(x + dx, y, z + dz):
                    s.t.put(x + dx, y, z + dz, n_('bone_pile') if s.r.random() < .4 else n_('spilled_blood'))

    def campfire(s, n):
        G = s.t.G
        for x, y, z in s.spots(lambda x, y, z: s.outdoor(x, y, z, 2) and s.clear(x, y, z, 1, 2), n, 6, True):
            s.put(x, y, z, st(n_('bone_campfire'), lit='true'), 'campfire')
            for dx, dz in s.r.sample([(-1, 0), (1, 0), (0, -1), (0, 1)], 2):
                if s.free(x + dx, y, z + dz):
                    s.t.put(x + dx, y, z + dz, st(n_('bone_pile'), facing=s.r.choice(list(DIRS))))

    def gibbet(s, n):
        """A dark gallows post with an arm; the cage hangs from the arm over a stain."""
        G = s.t.G

        def ok(x, y, z):
            if not s.outdoor(x, y, z, 5):
                return False
            return any(all(s.floor(x + dx * i, y, z + dz * i, 5) for i in range(2)) for dx, dz in DIRS.values())
        for x, y, z in s.spots(ok, n, 5):
            for d, (dx, dz) in DIRS.items():
                if all(s.floor(x + dx * i, y, z + dz * i, 5) for i in range(2)):
                    break
            for h in range(4):
                s.t.put(x, y + h, z, 'dark_oak_log')
            s.t.put(x, y + 4, z, 'dark_oak_log')
            s.t.put(x + dx, y + 4, z + dz, st('dark_oak_log', axis='x' if dx else 'z'))
            s.put(x + dx, y + 3, z + dz, st(n_('gibbet_cage'), facing=s.r.choice(list(DIRS))), 'gibbet')
            s.t.put(x + dx, y, z + dz, s.r.choice([n_('bone_pile'), n_('spilled_blood')]))
            s.keep.update({(x + dx, y + h, z + dz) for h in range(4)})

    def rack(s, n):
        """Butcher's rack: two posts, a beam and carcasses on hooks dripping onto the ground."""
        G = s.t.G

        def ok(x, y, z):
            return all(s.outdoor(x + i, y, z, 4) for i in range(4))
        for x, y, z in s.spots(ok, n, 5):
            for h in range(3):
                s.t.put(x, y + h, z, 'spruce_fence')
                s.t.put(x + 3, y + h, z, 'spruce_fence')
            for i in range(4):
                s.t.put(x + i, y + 3, z, st('stripped_spruce_log', axis='x'))
            for i in (1, 2):
                s.put(x + i, y + 2, z, st(n_('meat_hook'), facing=s.r.choice(['north', 'south'])), 'hook')
                s.t.put(x + i, y, z, n_('spilled_blood'))
                s.keep.update({(x + i, y + 1, z)})

    def hooks(s, n):
        """Meat hooks hung from ceilings indoors (larders, crypts)."""
        G = s.t.G

        def ok(x, y, z):
            # y is the floor cell; the hook hangs two cells up, under a solid ceiling
            return s.solid(x, y + 3, z) and all(s.free(x, y + i, z) for i in range(3)) and not s.sky(x, y, z)
        for x, y, z in s.spots(ok, n, 4):
            s.put(x, y + 2, z, st(n_('meat_hook'), facing=s.r.choice(list(DIRS))), 'hook')
            s.t.put(x, y, z, n_('blood_pool') if s.r.random() < .5 else n_('spilled_blood'))

    def walls(s, n, ids, inside, h=1, facing_only=False):
        """Props hung on a wall face at height h above a floor cell; inside picks rooms or exteriors."""
        out = 0
        cands = []
        for x in range(1, s.t.sx - 1):
            for z in range(1, s.t.sz - 1):
                for y in range(1, s.t.sy - 3):
                    if not s.floor(x, y, z, h + 1):
                        continue
                    if inside != (not s.sky(x, y, z)):
                        continue
                    for d, (dx, dz) in DIRS.items():
                        if s.solid(x + dx, y + h, z + dz) and s.solid(x + dx, y, z + dz) and s.solid(x + dx, y + h + 1, z + dz):
                            cands.append((x, y, z, OPP[d]))
                            break
        s.r.shuffle(cands)
        for x, y, z, face in cands:
            if out >= n:
                break
            if s.near_placed(x, z, 3) or not s.free(x, y + h, z):
                continue
            s.put(x, y + h, z, st(n_(ids[out % len(ids)]), facing=face), 'wall')
            if ids[out % len(ids)] == 'chained_skeleton':
                s.t.put(x, y, z, n_('bone_pile') if s.r.random() < .5 else n_('spilled_blood'))
                if s.free(x, y + h + 1, z) and s.r.random() < .5:
                    s.t.put(x, y + h + 1, z, st(n_('blood_drip'), facing=face))
            out += 1

    def scatter(s, ids, n, inside=None, spread=2):
        G = s.t.G

        def ok(x, y, z):
            if inside is None:
                return s.outdoor(x, y, z, 1) or (not s.sky(x, y, z) and s.floor(x, y, z, 2))
            if inside:
                return not s.sky(x, y, z) and s.floor(x, y, z, 2)
            return s.outdoor(x, y, z, 1)
        for x, y, z in s.spots(ok, n, spread):
            k = s.r.choice(ids)
            s.put(x, y, z, st(n_(k), facing=s.r.choice(list(DIRS))) if k not in ('spilled_blood', 'blood_pool') else n_(k), k)

    def altar(s, n):
        for x, y, z in s.spots(lambda x, y, z: not s.sky(x, y, z) and s.clear(x, y, z, 1, 2), n, 6, True):
            s.put(x, y, z, st(n_('bloodied_altar'), facing=s.facing_out(x, z)), 'altar')
            for dx, dz in ((-1, 0), (1, 0), (0, 1), (0, -1)):
                if s.free(x + dx, y, z + dz) and s.r.random() < .6:
                    s.t.put(x + dx, y, z + dz, n_('blood_pool' if s.r.random() < .5 else 'spilled_blood'))

    def stakes(s, n):
        """Stake fields across the approaches: bundles and single stakes, outside the walls."""
        G = s.t.G
        cells = s.spots(lambda x, y, z: s.outdoor(x, y, z) and (x < s.x1 + 4 or x > s.x2 - 4 or z < s.z1 + 4 or z > s.z2 - 4), n, 2)
        for i, (x, y, z) in enumerate(cells):
            s.put(x, y, z, st(n_('stake_bundle' if i % 2 else 'sharpened_stake'), facing=s.facing_out(x, z)), 'stake')


def n_(k):
    return 'noctis:' + k


def gore_dress(t, name, seed=None):
    """Apply GORE_PLAN[name] to template t in place; returns the list of placed set pieces."""
    plan = GORE_PLAN.get(name)
    if not plan:
        return []
    g = Gore(t, seed if seed is not None else sum(map(ord, name)) * 7919)
    if 'gate' in plan:
        g.gate(plan['pikes'], plan['gate'], plan.get('brazier'), plan.get('avenue'))
    elif 'ring' in plan:
        g.ring(plan['pikes'], plan['ring'])
        if plan.get('brazier'):
            for x, y, z in g.spots(lambda x, y, z: g.outdoor(x, y, z), 2, 6, True):
                g.put(x, y, z, st(n_(plan['brazier']), lit='true'), 'brazier')
    if plan.get('pyre'):
        g.pyre(plan['pyre'])
    if plan.get('campfire'):
        g.campfire(plan['campfire'])
    if plan.get('gibbet'):
        g.gibbet(plan['gibbet'])
    if plan.get('rack'):
        g.rack(plan['rack'])
    if plan.get('altar'):
        g.altar(plan['altar'])
    if plan.get('trophy'):
        g.walls(plan['trophy'], ['wolf_skull_trophy', 'chained_skeleton', 'wolf_skull_trophy', 'blood_drip'], False)
    if plan.get('chained'):
        g.walls(plan['chained'], ['chained_skeleton', 'blood_drip'], True)
    if plan.get('hooks'):
        g.hooks(plan['hooks'])
    if plan.get('stakes'):
        g.stakes(plan['stakes'])
    if plan.get('slumped'):
        g.scatter(['slumped_skeleton'], plan['slumped'], None, 4)
    if plan.get('ribcage'):
        g.scatter(['ribcage'], plan['ribcage'], False, 6)
    if plan.get('bones'):
        g.scatter(['bone_pile'], plan['bones'], None, 3)
    if plan.get('inner_blood'):
        g.scatter(['spilled_blood', 'blood_pool', 'spilled_blood'], plan['inner_blood'], True, 2)
    if plan.get('splatter'):
        g.scatter(['spilled_blood', 'spilled_blood', 'blood_pool'], plan['splatter'], False, 2)
    return g.placed


# ================================================================ driver
def write_data(name, meta, size):
    dim = meta['dim']
    biomes = meta['biomes']
    tag = {'values': [b if b.startswith('#') else {'id': b, 'required': False} for b in biomes]}
    put_json(D / 'tags/worldgen/biome/has_structure' / (name + '.json'), tag)
    G = meta['G']
    sj = {'type': 'minecraft:jigsaw', 'biomes': '#noctis:has_structure/' + name,
          'max_distance_from_center': 116 if max(size[0], size[2]) > 64 else 80,
          'size': 1, 'spawn_overrides': {}, 'start_pool': n(name), 'step': meta['step'],
          'terrain_adaptation': meta['terrain'], 'use_expansion_hack': False}
    if meta['height'] is not None:
        sj['start_height'] = {'absolute': meta['height']}
    else:
        sj['start_height'] = {'absolute': -1 - G}
        sj['project_start_to_heightmap'] = meta['heightmap']
    put_json(W / 'structure' / (name + '.json'), sj)
    put_json(W / 'template_pool' / (name + '.json'), {'name': n(name), 'fallback': 'minecraft:empty', 'elements': [
        {'weight': 1, 'element': {'element_type': 'minecraft:single_pool_element', 'location': n(name),
                                  'processors': 'minecraft:empty', 'projection': 'rigid'}}]})
    if not meta.get('keep_set'):
        placement = {'type': 'minecraft:random_spread', 'spacing': meta['spacing'], 'separation': meta['sep'], 'salt': meta['salt']}
        if meta.get('avoid_giants'):        # same exclusion zone round the giants that the older overworld sets carry
            placement['exclusion_zone'] = {'other_set': 'noctis:giants_overworld', 'chunk_count': meta['avoid_giants']}
        put_json(W / 'structure_set' / (name + '.json'), {'structures': [{'structure': n(name), 'weight': 1}], 'placement': placement})


def main(only):
    results = []
    tiles = {}
    for name, meta in REG.items():
        if only and name not in only:
            continue
        t = meta['fn']()
        meta['G'] = t.G
        gore_dress(t, name)
        size, count = t.save()
        errs = validate(t)
        for e in errs[:25]:
            print('  INVALID', name, e)
        write_data(name, meta, size)
        tiles[name] = review(t, meta['cuts'] or (t.G + 4,))
        results.append((name, meta['dim'], size, count, [k for k, *_ in t.lairs]))
        print(f'{name:24s} {meta["dim"]:9s} size={size} blocks={count} lairs={[k for k, *_ in t.lairs]}', flush=True)
    if _unknown:
        print('unknown colours:', sorted(_unknown))
    if not only:
        gallery(tiles)
    write_loot()
    return results


GROUPS = {'overworld': 'structures-overworld-0.3.png', 'nether': 'structures-nether-end-0.3.png', 'end': 'structures-nether-end-0.3.png',
          'gehena': 'structures-gehena-0.3.png'}


def gallery(tiles):
    GAL.mkdir(parents=True, exist_ok=True)
    for fname in dict.fromkeys(GROUPS.values()):
        names = [k for k in tiles if GROUPS[REG[k]['dim']] == fname]
        if not names:
            continue
        cols = 4 if len(names) > 6 else 3
        TW, TH = 520, 460
        rows = (len(names) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * TW, rows * TH), (14, 12, 18))
        for i, k in enumerate(names):
            im = tiles[k].copy()
            im.thumbnail((TW - 8, TH - 30))
            x, y = (i % cols) * TW, (i // cols) * TH
            sheet.paste(im, (x + (TW - im.width) // 2, y + 26 + (TH - 30 - im.height) // 2))
            label_at(sheet, x + 4, y + 2, k + f'  [{REG[k]["dim"]}]')
        sheet.save(GAL / fname)


def label_at(img, x, y, text):
    d = ImageDraw.Draw(img)
    try:
        f = ImageFont.truetype('arial.ttf', 17)
    except Exception:
        f = ImageFont.load_default()
    d.text((x, y), text, fill=(240, 225, 210), font=f)


THEME = {
    'vesper': ['rune_sanguis', 'rune_leech', 'rune_umbra', 'bloodstone', 'blood_vial', 'bloodrose_seeds'],
    'strigoi': ['rune_leech', 'rune_vitae', 'blood_vial', 'bloodstone'],
    'lilin': ['rune_umbra', 'rune_gale', 'blank_rune', 'ichor'],
    'draugr': ['rune_ember', 'rune_ward', 'bloodstone', 'blank_rune'],
    'frost': ['rune_rime', 'rune_fang', 'moonsteel'],
    'moonhowl': ['rune_lupus', 'rune_gale', 'moonsteel'],
    'bloodmaw': ['rune_fang', 'rune_ember', 'moonsteel'],
    'thornhide': ['rune_thorn', 'rune_vitae', 'moonsteel'],
    'dawn': ['rune_sol', 'rune_ward', 'rune_aegis', 'sunstone'],
    'gunwarden': ['rune_haste', 'rune_aegis', 'sunstone'],
    'arcanum': ['rune_fortune', 'rune_gale', 'rune_sol', 'sunstone', 'blank_rune'],
    'nightblade': ['rune_umbra', 'rune_haste', 'sunstone'],
    'witchfinder': ['rune_sol', 'rune_ward', 'sunstone'],
    'hunters': ['rune_sol', 'rune_aegis', 'sunstone'],
    'vharn': ['rune_ember', 'rune_sanguis', 'eclipse_shard', 'gehenite_ingot'],
    'nyx': ['rune_umbra', 'rune_gale', 'eclipse_shard'],
    'void': ['rune_umbra', 'eclipse_shard', 'blank_rune'],
    'thorn': ['royal_garnet', 'rune_thorn', 'rune_sanguis', 'gehenite_ingot'],
    'ivory': ['veil_silver', 'rune_rime', 'rune_ward', 'gehenite_ingot'],
    'cinder': ['cinder_opal', 'rune_ember', 'gehenite_ingot'],
    'ashen': ['veil_silver', 'rune_lupus', 'rune_rime', 'gehenite_ingot'],
    'penitent': ['cinder_opal', 'rune_sol', 'rune_vitae', 'gehenite_ingot'],
    'sunken': ['royal_garnet', 'rune_sanguis', 'rune_leech', 'gehenite_ingot'],
    'seraph': ['eclipse_shard', 'gehenite_ingot', 'primordial_core', 'royal_garnet', 'veil_silver', 'cinder_opal'],
}
VANILLA = {1: [('iron_ingot', 10, 1, 4), ('gold_ingot', 6, 1, 3), ('book', 6, 1, 3), ('bread', 6, 1, 4), ('arrow', 5, 4, 12), ('emerald', 3, 1, 3)],
           2: [('gold_ingot', 8, 2, 5), ('diamond', 4, 1, 2), ('emerald', 5, 1, 4), ('golden_apple', 3, 1, 1), ('experience_bottle', 4, 1, 4), ('name_tag', 2, 1, 1)],
           3: [('gold_ingot', 8, 3, 7), ('diamond', 6, 1, 3), ('netherite_scrap', 2, 1, 1), ('golden_apple', 4, 1, 2), ('experience_bottle', 5, 2, 6), ('ender_pearl', 4, 1, 3)],
           4: [('diamond', 8, 1, 4), ('netherite_scrap', 4, 1, 2), ('enchanted_golden_apple', 1, 1, 1), ('golden_apple', 5, 1, 3), ('experience_bottle', 6, 3, 8), ('echo_shard', 2, 1, 2)]}
LOOT_USED = {}


def entry(name, w, lo, hi):
    e = {'type': 'minecraft:item', 'name': name, 'weight': w}
    if hi > 1:
        e['functions'] = [{'function': 'minecraft:set_count', 'count': {'type': 'minecraft:uniform', 'min': lo, 'max': hi}}]
    return e


def bjorn_loot(table):
    """Raiders' plunder of the Bjornheim hold: honey and mead stores, pelts, axes, the clan's runes and gear, and coin."""
    e = entry
    gear = ['initiate_bjorn_' + p for p in ('helmet', 'chestplate', 'leggings', 'boots', 'blade')] + \
           ['bjorn_' + p for p in ('helmet', 'chestplate', 'leggings', 'boots', 'blade')]
    pools = [
        {'rolls': {'type': 'minecraft:uniform', 'min': 2, 'max': 4}, 'entries': [
            e('minecraft:honeycomb', 8, 2, 6), e('minecraft:honey_bottle', 8, 1, 4), e(n('beast_pelt'), 8, 1, 4), e('minecraft:iron_axe', 3, 1, 1),
            e(n('moonsteel'), 4, 1, 3), e(n('wolfsbane'), 3, 1, 3), e('minecraft:cooked_porkchop', 5, 2, 5), e('minecraft:leather', 5, 2, 6),
            e(n('beast_draught'), 3, 1, 2), e(n('barkskin_salve'), 3, 1, 2)]},
        {'rolls': {'type': 'minecraft:uniform', 'min': 2, 'max': 4}, 'entries': [
            e('minecraft:emerald', 8, 2, 6), e('minecraft:gold_ingot', 6, 1, 4), e('minecraft:iron_ingot', 7, 2, 5), e('minecraft:arrow', 4, 4, 12),
            e('minecraft:experience_bottle', 3, 1, 3), {'type': 'minecraft:item', 'name': 'minecraft:book', 'weight': 3,
                                                       'functions': [{'function': 'minecraft:enchant_randomly'}]}]},
        {'rolls': 1, 'entries': [e(n(i), 4, 1, 1) for i in ('rune_aegis', 'rune_ward', 'rune_lupus', 'rune_fang', 'blank_rune')] +
                                [e(n(g), 1, 1, 1) for g in gear] + [{'type': 'minecraft:empty', 'weight': 18}]}]
    return {'type': 'minecraft:chest', 'pools': pools, 'random_sequence': n('chests/' + table)}


def write_loot():
    for table, sid in LOOT_USED.items():
        meta = REG.get(sid, {})
        dim = meta.get('dim', 'overworld')
        lair = any(k in table for k in ('crypt', 'lair', 'undercroft', 'camp', 'pyre')) or table in ('vharn_citadel', 'nyx_sanctum', 'seraph_gate')
        tier = {'overworld': 2 if lair else 1, 'nether': 3, 'end': 3, 'gehena': 4}[dim]
        if table.startswith('bjorn'):
            put_json(D / 'loot_table/chests' / (table + '.json'), bjorn_loot(table))
            continue
        key = next((k for k in THEME if table.startswith(k)), 'dawn')
        theme = THEME[key]
        pools = [
            {'rolls': {'type': 'minecraft:uniform', 'min': 2, 'max': 4}, 'entries': [entry(n(i), 6, 1, 2 + tier) for i in theme] +
             [entry(n('ichor'), 8, 1, 2 * tier), entry(n('blood_vial'), 6, 1, 3), entry(n('blank_rune'), 4, 1, 2)]},
            {'rolls': {'type': 'minecraft:uniform', 'min': 2, 'max': 3 + tier}, 'entries': [entry('minecraft:' + a, w, lo, hi) for a, w, lo, hi in VANILLA[tier]]},
            {'rolls': 1, 'entries': [{'type': 'minecraft:item', 'name': 'minecraft:book', 'weight': 3,
                                      'functions': [{'function': 'minecraft:enchant_randomly'}]},
                                     {'type': 'minecraft:empty', 'weight': 4 - min(tier, 3)}]}]
        put_json(D / 'loot_table/chests' / (table + '.json'), {'type': 'minecraft:chest', 'pools': pools,
                                                                'random_sequence': n('chests/' + table)})


if __name__ == '__main__':
    main(sys.argv[1:])
