"""Art, models, recipes and translations for the Armory (src/main/java/br/noctis/Armory.java) and
the bloodline capes drawn by Mantle.java.

Run from the project root:  python tools/armory.py [--review DIR]
Writes item sprites, bow and crossbow pull stages, 3D shield models, socket overlays, item
definitions, shaped recipes (data/noctis/recipe/armory/), enchantable tags, cape textures and
translations, then the gallery sheets docs/gallery/armory-0.3.png and capes-0.3.png.
Uses Pillow only. Also exports the small model renderer and sheet helpers used by alchemy.py.
"""
import io
import json
import math
import random
import sys
import zipfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atelier import RAMPS, RES, TEX, draw, grid, mix, paint, ramp, rgb, ring  # noqa: E402
from palette import LINES  # noqa: E402
from bjorn_decor import BRONZE as _BJ_BRONZE, KNOT7, OAK as _BJ_OAK, WOAD as _BJ_WOAD  # noqa: E402
RAMPS.setdefault('woad', _BJ_WOAD)      # the Bjornheim Hold's shield ramps
RAMPS.setdefault('oak', _BJ_OAK)
RAMPS.setdefault('bronze', _BJ_BRONZE)

ROOT = RES.parents[2]
A = RES / 'assets/noctis'
D = RES / 'data/noctis'
JAR = ROOT / 'build/moddev/artifacts/minecraft-patched-26.1.0.19-beta-merged.jar'
GALLERY = ROOT / 'docs/gallery'
_jar = None


# ------------------------------------------------------------------ shared helpers
def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2), encoding='utf8')


def no(x):
    return 'noctis:' + x


def save_png(rel, im):
    p = TEX / (rel + '.png')
    p.parent.mkdir(parents=True, exist_ok=True)
    im.save(p)


def vanilla(path):
    """A texture or JSON file from the vanilla jar, for comparisons and copied behaviour."""
    global _jar
    if _jar is None:
        _jar = zipfile.ZipFile(JAR)
    data = _jar.read('assets/minecraft/' + path)
    return json.loads(data) if path.endswith('.json') else Image.open(io.BytesIO(data)).convert('RGBA')


def merge_lang(names):
    """Read-modify-write both language files, only adding or refreshing our own keys."""
    for l in ('en_us', 'pt_br'):
        p = A / 'lang' / (l + '.json')
        lang = json.loads(p.read_text(encoding='utf8'))
        lang.update(names)
        p.write_text(json.dumps(lang, indent=2, ensure_ascii=False), encoding='utf8')


def tag(kind, name, ids, ns='minecraft'):
    p = RES / 'data' / ns / 'tags' / kind / (name + '.json')
    v = json.loads(p.read_text(encoding='utf8')) if p.exists() else dict(replace=False, values=[])
    v['values'] = list(dict.fromkeys(v['values'] + [no(i) for i in ids]))
    put(p, v)


def shaped(folder, id, pattern, key, count=1, category='equipment'):
    out = dict(type='minecraft:crafting_shaped', category=category,
               key={k: (v if ':' in v else 'minecraft:' + v) for k, v in key.items()},
               pattern=pattern, result=dict(id=no(id)))
    if count > 1:
        out['result']['count'] = count
    used = set(''.join(pattern)) - {' '}
    assert used == set(key), (id, used, set(key))
    put(D / 'recipe' / folder / (id + '.json'), out)
    return out


def known_items():
    return {p.stem for p in (A / 'items').glob('*.json')}


def check_recipes(folder, extra=()):
    """Every noctis ingredient must have an item definition (or be registered by Java)."""
    items = known_items() | set(extra)
    for p in sorted((D / 'recipe' / folder).glob('*.json')):
        r = json.loads(p.read_text(encoding='utf8'))
        for v in r['key'].values():
            if v.startswith('noctis:'):
                assert v[7:] in items, (p.name, v)


def pad(rows):
    rows = grid(rows)
    for i, r in enumerate(rows):
        assert len(r) == 16, f'row {i} has {len(r)}: {r!r}'
    assert len(rows) == 16, len(rows)
    return rows


def line(a, b):
    (x0, y0), (x1, y1) = a, b
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x1 > x0 else -1), (1 if y1 > y0 else -1)
    err = dx + dy
    out = []
    while True:
        out.append((x0, y0))
        if (x0, y0) == (x1, y1):
            return out
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def mirror(rows):
    """Complete a bow drawn above the y = x diagonal by transposing it below. Transposing keeps
    the top-left light, so the lower limb needs no reshading."""
    rows = [list(r) for r in pad(rows)]
    for y in range(16):
        for x in range(16):
            if rows[y][x] == '.' and rows[x][y] != '.':
                rows[y][x] = rows[x][y]
    return [''.join(r) for r in rows]


def outlined(rows, *ramps):
    return draw(ring(pad(rows), corners=False), *ramps)


# ------------------------------------------------------------------ model renderer (review only)
def _rot(rx, ry, rz):
    """JOML rotationXYZ: v' = Rx * Ry * Rz * v, angles in degrees."""
    a, b, c = (math.radians(t) for t in (rx, ry, rz))
    X = [[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]
    Y = [[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]]
    Z = [[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]]

    def mul(m, n):
        return [[sum(m[i][k] * n[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    return mul(mul(X, Y), Z)


def _app(m, v):
    return [sum(m[i][k] * v[k] for k in range(3)) for i in range(3)]


def _axis(p, axis, ang, origin):
    if not ang:
        return list(p)
    c, s = math.cos(ang), math.sin(ang)
    x, y, z = (p[i] - origin[i] for i in range(3))
    if axis == 'x':
        y, z = y * c - z * s, y * s + z * c
    elif axis == 'y':
        x, z = x * c + z * s, -x * s + z * c
    else:
        x, y = x * c - y * s, x * s + y * c
    return [x + origin[0], y + origin[1], z + origin[2]]


NORMAL = dict(west=(-1, 0, 0), east=(1, 0, 0), down=(0, -1, 0), up=(0, 1, 0), north=(0, 0, -1), south=(0, 0, 1))


def render(elements, textures, display=None, size=96, light=(-.35, .55, 1), ambient=.42, tint=None, bg=None):
    """Orthographic render of model elements through one item display transform, the way the
    inventory draws an item (display=None: the block-in-GUI view). textures: '#key' -> Image."""
    if display is None:
        display = dict(rotation=[30, 225, 0], translation=[0, 0, 0], scale=[.625] * 3)
    R = _rot(*display.get('rotation', [0, 0, 0]))
    Rt = [[R[j][i] for j in range(3)] for i in range(3)]
    T = [t / 16 for t in display.get('translation', [0, 0, 0])]
    S = display.get('scale', [1, 1, 1])[0]
    L = [c / math.sqrt(sum(x * x for x in light)) for c in light]
    im = Image.new('RGBA', (size, size), bg or (0, 0, 0, 0))
    depth = [[-1e9] * size for _ in range(size)]

    def to_display(p):
        q = [(c / 16 - .5) * S for c in p]
        q = _app(R, q)
        return [q[i] + T[i] for i in range(3)]

    for e in elements:
        f, t = e['from'], e['to']
        r = e.get('rotation')
        ang = math.radians(r['angle']) if r and r.get('angle') else 0
        corners = [[x, y, z] for x in (f[0], t[0]) for y in (f[1], t[1]) for z in (f[2], t[2])]
        if ang:
            corners = [_axis(c, r['axis'], ang, r['origin']) for c in corners]
        pts = [to_display(c) for c in corners]
        xs = [(p[0] + .5) * size for p in pts]
        ys = [(.5 - p[1]) * size for p in pts]
        x0, x1 = max(0, int(min(xs)) - 1), min(size - 1, int(max(xs)) + 1)
        y0, y1 = max(0, int(min(ys)) - 1), min(size - 1, int(max(ys)) + 1)
        dm = _app(Rt, [0, 0, -1])
        dm = [c * 16 / S for c in dm]
        if ang:
            dm = _axis(dm, r['axis'], -ang, [0, 0, 0])
        for sy in range(y0, y1 + 1):
            for sx in range(x0, x1 + 1):
                u, v = (sx + .5) / size - .5, .5 - (sy + .5) / size
                od = [u - T[0], v - T[1], 50 - T[2]]
                om = _app(Rt, od)
                om = [c * 16 / S + 8 for c in om]
                if ang:
                    om = _axis(om, r['axis'], -ang, r['origin'])
                tmin, tmax, face = -1e9, 1e9, None
                ok = True
                for i, (neg, pos) in enumerate([('west', 'east'), ('down', 'up'), ('north', 'south')]):
                    if abs(dm[i]) < 1e-9:
                        if not (f[i] - 1e-6 <= om[i] <= t[i] + 1e-6):
                            ok = False
                            break
                        continue
                    t1, t2 = (f[i] - om[i]) / dm[i], (t[i] - om[i]) / dm[i]
                    fa = neg if dm[i] > 0 else pos
                    if t1 > t2:
                        t1, t2 = t2, t1
                    if t1 > tmin:
                        tmin, face = t1, fa
                    tmax = min(tmax, t2)
                if not ok or face is None or tmin > tmax + 1e-6:
                    continue
                spec = e['faces'].get(face)
                if not spec:
                    continue
                z = 50 - tmin * S / 16
                if z <= depth[sy][sx]:
                    continue
                p = [om[i] + dm[i] * tmin for i in range(3)]

                def frac(val, a, b):
                    return 0 if b == a else (val - a) / (b - a)
                if face == 'north':
                    s, q = frac(p[0], t[0], f[0]), frac(p[1], t[1], f[1])
                elif face == 'south':
                    s, q = frac(p[0], f[0], t[0]), frac(p[1], t[1], f[1])
                elif face == 'west':
                    s, q = frac(p[2], f[2], t[2]), frac(p[1], t[1], f[1])
                elif face == 'east':
                    s, q = frac(p[2], t[2], f[2]), frac(p[1], t[1], f[1])
                elif face == 'up':
                    s, q = frac(p[0], f[0], t[0]), frac(p[2], f[2], t[2])
                else:
                    s, q = frac(p[0], f[0], t[0]), frac(p[2], t[2], f[2])
                s, q = min(max(s, 0), .9999), min(max(q, 0), .9999)
                for _ in range(spec.get('rotation', 0) // 90):
                    s, q = q, 1 - s
                uv = spec.get('uv') or {
                    'down': [f[0], 16 - t[2], t[0], 16 - f[2]], 'up': [f[0], f[2], t[0], t[2]],
                    'north': [16 - t[0], 16 - t[1], 16 - f[0], 16 - f[1]], 'south': [f[0], 16 - t[1], t[0], 16 - f[1]],
                    'west': [f[2], 16 - t[1], t[2], 16 - f[1]], 'east': [16 - t[2], 16 - t[1], 16 - f[2], 16 - f[1]]}[face]
                tex = textures[spec['texture']]
                uu = (uv[0] + (uv[2] - uv[0]) * s) / 16 * tex.width
                vv = (uv[1] + (uv[3] - uv[1]) * q) / 16 * tex.width   # square sprites; strips use the first frame
                px = tex.getpixel((min(tex.width - 1, max(0, int(uu))), min(tex.width - 1, max(0, int(vv)))))
                if px[3] < 128:
                    continue
                if 'tintindex' in spec and tint:
                    px = tuple(px[i] * tint[i] // 255 for i in range(3)) + (255,)
                n = list(NORMAL[face])
                if ang:
                    n = _axis(n, r['axis'], ang, [0, 0, 0])
                n = _app(R, n)
                b = 1.0 if e.get('shade', True) is False else ambient + (1 - ambient) * max(0, sum(n[i] * L[i] for i in range(3)))
                depth[sy][sx] = z
                im.putpixel((sx, sy), tuple(min(255, int(px[i] * b)) for i in range(3)) + (255,))
    return im


# ------------------------------------------------------------------ review sheets
try:
    FONT = ImageFont.load_default(size=13)
    SMALL = ImageFont.load_default(size=11)
except TypeError:  # older Pillow
    FONT = SMALL = ImageFont.load_default()


def board(title, rows, path, scale=6, label_w=150):
    """Labelled review sheet: each row is (label, [(caption, image)]). 16x16 sprites are drawn at
    scale; anything larger is fitted to the same cell. Every row also repeats its sprites at 1x on
    the inventory grey at the right, the size players see them."""
    cell = 16 * scale
    widest = max(len(items) for _, items in rows)
    gap = 10
    one_x = label_w + widest * (cell + gap) + 20
    W = one_x + widest * 18 + 30
    H = 40 + len(rows) * (cell + 30)
    out = Image.new('RGBA', (W, H), (139, 139, 139, 255))
    d = ImageDraw.Draw(out)
    d.text((10, 10), title, fill=(16, 16, 16), font=FONT)
    d.text((one_x, 10), '1x', fill=(16, 16, 16), font=FONT)
    for j, (label, items) in enumerate(rows):
        y = 36 + j * (cell + 30)
        d.text((10, y + cell // 2 - 6), label, fill=(16, 16, 16), font=FONT)
        for i, (cap, im) in enumerate(items):
            x = label_w + i * (cell + gap)
            k = min(cell / im.width, cell / im.height)
            big = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.NEAREST)
            out.alpha_composite(big, (x + (cell - big.width) // 2, y + (cell - big.height) // 2))
            d.text((x, y + cell + 2), cap[:18], fill=(30, 30, 30), font=SMALL)
            small = im if im.width == 16 else im.resize((16, 16), Image.LANCZOS) if im.width == im.height else None
            if small is not None:
                out.alpha_composite(small.crop((0, 0, 16, 16)), (one_x + i * 18, y + cell // 2 - 8))
    path.parent.mkdir(parents=True, exist_ok=True)
    out.save(path)
    return out


# ------------------------------------------------------------------ the weapons
TIER = {1: 'Common', 2: 'Fine', 3: 'Masterwork', 4: 'Relic'}
# id, name, family, tier: mirrors Armory.ALL
ARMS = [
    ('reaper_scythe', "Reaper's Scythe", 'scythe', 1), ('sanguine_scythe', 'Sanguine Scythe', 'scythe', 2),
    ('gehenite_reaper', 'Gehenite Reaper', 'scythe', 3), ('last_night', 'Scythe of the Last Night', 'scythe', 4),
    ('yew_longbow', 'Yew Longbow', 'bow', 1), ('bone_recurve', 'Bone Recurve', 'bow', 2),
    ('gehenite_warbow', 'Gehenite Warbow', 'bow', 3), ('starfall_bow', 'Starfall Bow', 'bow', 4),
    ('hunters_crossbow', "Hunter's Crossbow", 'crossbow', 1), ('gehenite_arbalest', 'Gehenite Arbalest', 'crossbow', 3),
    ('repeating_crossbow', 'Repeating Crossbow', 'shotgun', 2), ('double_barrel', 'Double-Barrel Scattergun', 'shotgun', 2),
    ('dragonmouth', 'Dragonmouth', 'shotgun', 3), ('flintlock_pistol', 'Flintlock Pistol', 'pistol', 1),
    ('pepperbox_revolver', 'Pepperbox Revolver', 'pistol', 2), ('ember_pistol', 'Ember Pistol', 'pistol', 3),
    ('eclipse_handcannon', 'Eclipse Handcannon', 'pistol', 4), ('vesper_aegis', 'Vesper Aegis', 'shield', 2),
    ('wolfhide_buckler', 'Wolfhide Buckler', 'shield', 1), ('dawn_pavise', 'Dawn Pavise', 'shield', 2),
    ('gehenite_bulwark', 'Gehenite Bulwark', 'shield', 3), ('eclipse_ward', 'Eclipse Ward', 'shield', 4),
    ('skald_roundshield', 'Hearthguard Roundshield', 'shield', 2),
]


def sockets_for(tier):
    return 3 if tier >= 4 else 2 if tier >= 2 else 1


# ---- scythes: blade across the top, snath down to the bottom-left corner
SCYTHES = {
    'reaper_scythe': ("""
................
....00000000.0..
..00444444440e0.
.04533333330d0..
.0530044440e0...
.040..0000d0....
.030....0e0.....
..0....0d0......
......0e0.......
.....0d0........
....0e0.........
...0B0..........
..0C0...........
.0B0............
0e0.............
.0..............""", ['iron', 'wood', 'leather']),
    'sanguine_scythe': ("""
..........0.....
...000000030.0..
.004554444430e0.
04533333333CB0..
05300444440B0...
040..0z0z0d0....
040..0y00e0.....
030..0x0d0......
.0....0e0.......
.....0d0........
....0e0.........
...0x0..........
..0w0...........
.0x0............
0C0.............
.0..............""", ['bloodsteel', 'bark', 'gold', 'blood']),
    'gehenite_reaper': ("""
....0..0..0.....
...030030030.0..
..00344444440e0.
.043x3333x30d0..
.0z300zzyy0e0...
.0y0..0000d0....
.0x0....0e0.....
..0....0y0......
......0e0.......
.....0d0........
....0y0.........
...0e0..........
..0d0...........
.0y0............
0d0.............
00..............""", ['obsid', 'blackiron', 'violet', 'ichor']),
    'last_night': ("""
.............0..
..0000000000.*0.
.045555555540e0.
04DC*DCD*DC0d0..
05*00yyzzz0e0...
0z0...0000c0....
0y0.....0e0.....
0y0....0c0......
.0....0e00......
.....0c0c0......
....0e00........
...0c0c0........
..0e00..........
.0c0............
0e0.............
.0..............""", ['silver', 'bone', 'nightblue', 'moon']),
}


def scythe(id):
    rows, ramps = SCYTHES[id]
    return draw(pad(rows), *ramps)


# ---- bows: upper limb above the diagonal, mirrored below; string and arrow drawn per stage
BOWS = {
    'yew_longbow': ("""
................
...........4444E
........44433...
......4432......
....cb32........
.....b..........
................
................
................
................
................
................
................
................
................
................""", ['tan', 'oxblood', 'bone'], (15, 2), (2, 15), '#4a4540'),
    'bone_recurve': ("""
...............D
..........DEEbD.
........EEbC....
......EDC.......
....cbD.........
.....c..........
................
................
................
................
................
................
................
................
................
................""", ['leather', 'oxblood', 'ivory'], (14, 2), (2, 14), '#6e6250'),
    'gehenite_warbow': ("""
..............x0
...........4434.
.........44332..
.......4432y....
.....4332y......
....ed3y........
.....c..........
................
................
................
................
................
................
................
................
................""", ['obsid', 'blackiron', 'ichor', 'ichor'], (14, 2), (2, 14), '#7a4fb0'),
    'starfall_bow': ("""
..............*.
...........5554.
........55443...
......5443......
....ED43........
.....*..........
................
................
................
................
................
................
................
................
................
................""", ['silver', 'nightblue', 'gold'], (14, 2), (2, 14), '#9fe0ff'),
}
ARROW = ('#3b2a14', '#896727', '#d8d8d8', '#ffffff')


def bow(id):
    """Standby and three pull stages. The nock slides back along the diagonal and the arrow,
    a fixed length, slides with it: the vanilla bow's rhythm."""
    rows, ramps, top, bottom, string = BOWS[id]
    base = ring(mirror(rows), corners=False)
    body = draw(base, *ramps)
    frames = []
    for stage, nock, head in [(0, None, None), (1, (10, 10), (1, 1)), (2, (11, 11), (2, 2)), (3, (12, 12), (3, 3))]:
        im = body.copy()
        path = line(top, bottom) if nock is None else line(top, nock) + line(nock, bottom)
        for x, y in path:
            if base[y][x] == '.':
                im.putpixel((x, y), rgb(string))
        if nock:
            hx, hy = head
            n = nock[0] - hx
            for k in range(n + 1):
                x, y = hx + k, hy + k
                if k == 0:
                    im.putpixel((x, y), rgb(ARROW[3]))
                elif k == 1:
                    for c in [(x, y), (x - 1, y), (x, y - 1)]:
                        im.putpixel(c, rgb(ARROW[2]))
                else:
                    im.putpixel((x, y), rgb(ARROW[1]))
                    if k < n:
                        im.putpixel((x - 1, y), rgb(ARROW[0]))
        frames.append(im)
    return frames, base


# ---- crossbows: prod across the upper left, stock down to the bottom-right corner
CROSSBOWS = {
    'hunters_crossbow': ("""
................
......cddddddc..
....dc......bC..
...e............
................
................
................
................
................
................
................
................
................
................
................
................""", """
................
................
................
................
....CD..........
....3432........
.....3432.......
......3432......
.......3432.....
......b.3CDD....
.....c...3432...
..........3432..
..........334432
...........34432
............3432
.............33.""", ['wood', 'iron', 'brass'], (13, 3), (3, 13), '#b8a888'),
    'gehenite_arbalest': ("""
...............y
.......deeeeedex
.....edcxccxccd.
....ed..........
...ec...........
...x............
................
................
................
................
................
................
................
................
................
................""", """
................
................
................
................
....xy..........
....3432........
.....3432.......
......3432......
.......3432.....
......c.3yx2....
.....d...3432...
..........3432..
..........334432
...........344dd
............3cc.
.............3..""", ['blackiron', 'obsid', 'brass', 'ichor'], (14, 3), (3, 14), '#9a7ac0'),
}
XSTATES = ['standby', 'pulling_0', 'pulling_1', 'pulling_2', 'arrow', 'firework']


def crossbow(id):
    prod, stock, ramps, a, b, string = CROSSBOWS[id]
    base = ring(paint(mirror(prod), [r.replace('.', ' ') for r in pad(stock)]), corners=False)
    body = draw(base, *ramps)
    frames = {}
    for name, latch in zip(XSTATES, [None, (9, 9), (11, 11), (12, 12), (12, 12), (12, 12)]):
        im = body.copy()
        path = line(a, b) if latch is None else line(a, latch) + line(latch, b)
        for x, y in path:
            if base[y][x] == '.':
                im.putpixel((x, y), rgb(string))
        if name == 'arrow':           # a bolt in the groove, head past the prod
            for k in range(3, 12):
                im.putpixel((k, k), rgb('#896727' if k % 2 else '#6d4f18'))
            for x, y, c in [(1, 1, '#ffffff'), (2, 1, '#d8d8d8'), (1, 2, '#d8d8d8'), (2, 2, '#b1b1b1'),
                            (3, 2, '#6d6d6d'), (2, 3, '#6d6d6d')]:
                im.putpixel((x, y), rgb(c))
        if name == 'firework':        # a rocket, red and white, nose past the prod
            for k in range(3, 11):
                im.putpixel((k, k), rgb('#d62a2a' if k % 3 else '#f4f4f4'))
                im.putpixel((k + 1, k), rgb('#992929'))
            for x, y, c in [(0, 0, '#d62a2a'), (1, 0, '#b92929'), (0, 1, '#b92929'), (1, 1, '#f4f4f4'),
                            (2, 1, '#d62a2a'), (1, 2, '#d62a2a'), (2, 2, '#f4f4f4'), (3, 2, '#841b1b'), (2, 3, '#6d1717')]:
                im.putpixel((x, y), rgb(c))
        frames[name] = im
    return frames, base


# ---- firearms: drawn level, muzzle to the right, grip down at the back
GUNS = {
    'flintlock_pistol': ("""
................
................
................
................
...33...........
....3...........
..ee4C444444444C
.eddBB22222222BB
.eddcBdddddddddA
eddc.aA.........
eddcAA..........
eddc............
.edc............
.CBC............
................
................""", ['iron', 'wood', 'brass']),
    'pepperbox_revolver': ("""
................
................
................
................
....43..........
...e43C44444444C
..eddB1222222211
.edddB34444444C1
.eddcB1222222211
.edc.aBCCCCCCCB.
eddcAA..........
eddc............
.edc............
.ACB............
................
................""", ['pewter', 'bark', 'gold']),
    'ember_pistol': ("""
................
................
................
................
...3............
...43B44444444y.
..edB3x2x2x2x23w
.edddB33333333xv
.eddcBvCcccccAw.
eddc.aB.........
eddcBB..........
eddc............
.edc............
.ycy............
................
................""", ['blackiron', 'rust', 'copper', 'opal']),
    'eclipse_handcannon': ("""
................
................
................
................
....3........DE.
...343D33333DCED
..ea2BD3yzy3DC1E
.eaa1BD2y0x2DC1D
.eaabBD1xwx1DC1D
eab.aCD22222DCDC
eabCC........CD.
eab.............
.eab............
.CDC............
................
................""", ['obsid', 'ink', 'gold', 'ichor']),
    'double_barrel': ("""
................
................
................
................
................
.....3..........
....e43C44444441
..eedBB33333333.
.edddBB11111111.
.eddddB44444441.
eddddcBcccccccc.
edddd.aA........
.dd....A........
................
................
................""", ['iron', 'wood', 'brass']),
    'dragonmouth': ("""
................
................
................
................
............CDE.
.....3.....CDxwE
....e43C444CuvwD
..eedBB2222CvuwD
.edddddcccCDxwD.
eddddd.aA..CDE..
.dd.....A.......
................
................
................
................
................""", ['blackiron', 'bark', 'brass', 'opal']),
    'repeating_crossbow': ("""
................
............d...
.....CCC....wd..
....CDuDC...w.d.
....DuEuD..w..d.
....CDuDC..w..d.
.....CCC..w...c.
..edc2244444442d
.eddddddddddddBc
eddddB....w...c.
eddc.B....w...c.
.dd........w.c..
...........wd...
............d...
................
................""", ['iron', 'wood', 'brass', 'bone']),
}


def firearm(id):
    rows, ramps = GUNS[id]
    return outlined(rows, *ramps)


# Held level in both hands: the barrel points forward and the grip hangs down in third person;
# in first person the gun is seen from the side, aimed into the screen and a little inward.
# The left-hand entries are written mirrored, as vanilla does: the renderer flips them back.
GUN_DISPLAY = {
    'thirdperson_righthand': dict(rotation=[0, 90, 90], translation=[0, 3, 2.5], scale=[.85, .85, .85]),
    'thirdperson_lefthand': dict(rotation=[0, -90, -90], translation=[0, 3, 2.5], scale=[.85, .85, .85]),
    'firstperson_righthand': dict(rotation=[0, 105, 0], translation=[1.13, 3.2, 1.13], scale=[.68, .68, .68]),
    'firstperson_lefthand': dict(rotation=[0, -75, 0], translation=[1.13, 3.2, 1.13], scale=[.68, .68, .68]),
}


# ---- shields: a board model built from the front silhouette
def disc(w, d, cy=11):
    r = d / 2
    cx = w / 2
    return [[(x + .5 - cx) ** 2 + (y + .5 - cy) ** 2 <= r * r for x in range(w)] for y in range(22)]


def kite(w=12):
    out = []
    for y in range(22):
        if y < 11:
            half = 6 if y else 5
        else:
            half = 6 - (y - 10) * 5.6 / 11
        out.append([abs(x + .5 - w / 2) < half for x in range(w)])
    return out


def pavise(w=12):
    return [[not (y == 0 and (x < 2 or x > 9)) and not (y == 1 and (x < 1 or x > 10)) for x in range(w)] for y in range(22)]


def tower(w=12):
    return [[not (y == 0 and x in (3, 4, 7, 8)) and not (y == 21 and x in (0, 11)) for x in range(w)] for y in range(22)]


def half(rows):
    """An emblem drawn as its left half and mirrored, so it sits exactly on the shield's vertical axis."""
    return '\n'.join(r + r[::-1] for r in rows.strip('\n').split('\n'))


# name: silhouette, width, board thickness, face / rim / back ramps, emblem (rows, top row, ramps), socket spots
SHIELDS = {
    'vesper_aegis': dict(shape=kite(), w=12, thick=1, base='sable', rim='gold', back='bark', noise=.1, ramps=['crimson', 'gold'],
                         emblem=(half("""
4...4
44.44
44444
44e44
.3444
..344
...34
....3
....e
...ee
...ed
....d"""), 2), sockets=[(5, 13), (2, 1), (8, 1)]),
    'wolfhide_buckler': dict(shape=disc(12, 12), w=12, thick=1, base='fur', rim='bone', back='leather', noise=.12, ramps=['bone', 'leather'],
                             emblem=(half("""
....b
..b..
.b...
.b..4
b..45
b..35
.b..3
.b...
..b..
....b"""), 6), sockets=[(5, 5), (2, 13), (8, 13)]),
    'dawn_pavise': dict(shape=pavise(), w=12, thick=1, base='ivory', rim='gold', back='wood', noise=.04, ramps=['gold', 'sun'],
                        emblem=(half("""
.....4
..4..4
...4.4
....ee
.44eff
....ee
...3.3
..3..3
.....3
.....4
.....4
.....3
.....4
.....3"""), 3), sockets=[(5, 0), (2, 18), (8, 18)]),
    'gehenite_bulwark': dict(shape=tower(), w=12, thick=2, base='obsid', rim='blackiron', back='blackiron', noise=.12, ramps=['ichor', 'violet'],
                             emblem=("""
....c55c....
...c5cc5c...
....c55c....
.....55.....
...c5555c...
.....55.....
.....55.....
..5..55..5..
..c5.55.5c..
...c5555c...""", 5), sockets=[(1, 2), (9, 2), (5, 17)]),
    'eclipse_ward': dict(shape=disc(14, 14), w=14, thick=1, base='obsid', rim='gold', back='obsid', noise=.08, ramps=['ichor', 'gold'],
                         emblem=("....", 6), sockets=[(6, 5), (3, 13), (9, 13)]),
    # Bjornheim Hold: a round plank shield, 15 px across so that its middle column (7) and middle row (10) are real pixels.
    # The face, the boss and the rune knot are painted in shield_textures().
    'skald_roundshield': dict(shape=disc(15, 15, 10.5), w=15, thick=1, base='oak', rim='bronze', back='wood', noise=0, ramps=['bronze', 'bronze'],
                              emblem=("....", 7), sockets=[(6, 15), (2, 9), (11, 9)]),
}


def _mask_edges(mask, x, y):
    def inside(i, j):
        return 0 <= j < len(mask) and 0 <= i < len(mask[0]) and mask[j][i]
    return inside(x, y - 1), inside(x - 1, y), inside(x, y + 1), inside(x + 1, y)


def shield_textures(id):
    """32x32 sheet: front at (0,0), back as seen from behind at (16,0), rim strip at x 30-31,
    handle at (0,24). The face is a bevelled panel inside a lit rim; the emblem sits centred."""
    s = SHIELDS[id]
    mask, w = s['shape'], s['w']
    base, rim, back = RAMPS[s['base']], RAMPS[s['rim']], RAMPS[s['back']]
    rng = random.Random(id)
    im = Image.new('RGBA', (32, 32))
    inner = [[mask[y][x] and all(_mask_edges(mask, x, y)) for x in range(w)] for y in range(22)]
    for y in range(22):
        for x in range(w):
            if not mask[y][x]:
                continue
            up, left, down, right = _mask_edges(mask, x, y)
            if not inner[y][x]:                       # the rim, lit on the top-left
                lv = 4 if (not up or not left) and (down or right) and not (not down or not right) else 2 if (not down or not right) else 3
                if (not up or not left) and (not down or not right):
                    lv = 3
                im.putpixel((x, y), rgb(rim[lv]))
                continue
            iu, il, idn, ir = _mask_edges(inner, x, y)
            lv = 3
            if rng.random() < s['noise']:
                lv += rng.choice((-1, 1))
            if not iu or not il:
                lv = 1 if s['base'] in ('sable', 'obsid') else 2   # inner shadow under the rim
            elif not idn or not ir:
                lv = 4
            im.putpixel((x, y), rgb(base[lv]))
    rows, oy = grid(s['emblem'][0]), s['emblem'][1]
    ox = (w - max(len(r) for r in rows)) // 2
    keys = ['012345', 'abcdef']
    for j, r in enumerate(rows):
        for i, k in enumerate(r):
            for n, ks in enumerate(keys):
                if k in ks and mask[oy + j][ox + i]:
                    im.putpixel((ox + i, oy + j), rgb(RAMPS[s['ramps'][n]][ks.index(k)]))
    if id == 'eclipse_ward':      # a ring of light round a dark moon, both centred on the disc (7, 11)
        for y in range(22):
            for x in range(w):
                dx, dy = x + .5 - 7, y + .5 - 11
                d = (dx * dx + dy * dy) ** .5
                if 4.5 <= d <= 5.9:
                    lit = dx + dy
                    im.putpixel((x, y), rgb(RAMPS['ichor'][4 if lit < -2.5 else 2 if lit > 2.5 else 3]))
                elif d < 3.3:
                    im.putpixel((x, y), rgb(RAMPS['obsid'][0 if d < 2.5 else 1]))
        for x, y in [(5, 9), (4, 10), (4, 11), (4, 12)]:
            im.putpixel((x, y), rgb(RAMPS['gold'][4]))
    if id == 'skald_roundshield':  # planks of oak and woad-blue, a bronze boss with the rune knot, all on the axis (7, 10)
        woad, oak, bronze = RAMPS['woad'], RAMPS['oak'], RAMPS['bronze']
        for y in range(22):
            for x in range(w):
                if not inner[y][x]:
                    continue
                k = abs(x - 7)                                                   # distance from the axis: planks 3, 2, 2, 2 px wide
                ramp_ = oak if k <= 1 or 4 <= k <= 5 else woad                   # oak in the middle, then woad, oak, woad
                lv = 1 if k in (1, 3, 5) else 4 if k in (2, 4, 6) else 3         # a dark seam, then the next plank's lit edge
                im.putpixel((x, y), rgb(ramp_[lv]))
        for y in range(22):                                                      # the boss: bronze, 9 px across, lit top left
            for x in range(w):
                dx, dy = x - 7, y - 10
                d = (dx * dx + dy * dy) ** .5
                if d <= 4.5:
                    lv = 4 if dx + dy < -2 else 2 if dx + dy > 2 else 3
                    if d > 3.7:
                        lv = 3 if dx + dy < -2 else 1 if dx + dy > 1 else 2
                    im.putpixel((x, y), rgb(bronze[lv]))
        for j, r in enumerate(KNOT7):                                            # the rune knot, carved dark into the boss
            for i, k in enumerate(r):
                if k == '#' and ((3 - i) ** 2 + (3 - j) ** 2) ** .5 <= 4.5:
                    im.putpixel((4 + i, 7 + j), rgb(woad[0]))
    if id == 'gehenite_bulwark':  # riveted iron bands top and bottom
        for y, lv in ((2, 3), (19, 2)):
            for x in range(1, 11):
                im.putpixel((x, y), rgb(rim[lv]))
        for x, y in [(2, 2), (9, 2), (2, 19), (9, 19)]:
            im.putpixel((x, y), rgb(rim[5]))
    # back: planks or plates as seen from behind (mirrored), dark border, two straps
    for y in range(22):
        for x in range(w):
            mx = w - 1 - x
            if not mask[y][mx]:
                continue
            if not inner[y][mx]:
                c = back[1]
            elif s['back'] in ('wood', 'bark'):
                c = back[2] if x % 4 == 0 else back[3 if (x + y * 3) % 7 else 4]
            elif s['back'] == 'leather':
                c = back[3 if (x * 3 + y) % 5 else 2]
            else:
                c = back[2 + ((x + y) % 6 == 0)]
            im.putpixel((16 + x, y), rgb(c))
    for x in range(w):
        for y in (8, 14):
            if inner[y][w - 1 - x]:
                im.putpixel((16 + x, y), rgb(RAMPS['leather'][2]))
    for y in range(22):           # rim strip for the edge faces
        im.putpixel((30, y), rgb(rim[3]))
        im.putpixel((31, y), rgb(rim[2]))
    for y in range(24, 32):       # handle: leather grip, iron posts
        for x in range(16):
            im.putpixel((x, y), rgb(RAMPS['leather'][2 + (y % 2)] if x < 8 else RAMPS['iron'][2 + (y % 3 == 0)]))
    return im


def boxes(mask):
    """Merge the rows of a silhouette into boxes: (c0, c1, r0, r1)."""
    runs = []
    for y, row in enumerate(mask):
        cur = []
        x = 0
        while x < len(row):
            if row[x]:
                x0 = x
                while x < len(row) and row[x]:
                    x += 1
                cur.append((x0, x))
            else:
                x += 1
        runs.append(cur)
    out = []
    open_ = {}
    for y in range(len(mask) + 1):
        cur = runs[y] if y < len(mask) else []
        nxt = {}
        for r in cur:
            nxt[r] = open_.pop(r, y)
        for (c0, c1), y0 in open_.items():
            out.append((c0, c1, y0, y))
        open_ = nxt
    return out


def shield_elements(id, tex='#shield'):
    s = SHIELDS[id]
    w, thick = s['w'], s['thick']
    z0, z1 = 2 - thick, 2
    els = []
    for c0, c1, r0, r1 in boxes(s['shape']):
        u = lambda a: a / 2
        els.append(dict(
            **{'from': [c0 - w / 2, 11 - r1, z0], 'to': [c1 - w / 2, 11 - r0, z1]},
            faces=dict(
                south=dict(uv=[u(c0), u(r0), u(c1), u(r1)], texture=tex),
                north=dict(uv=[u(16 + w - c1), u(r0), u(16 + w - c0), u(r1)], texture=tex),
                east=dict(uv=[15, u(r0), 15.5, u(r1)], texture=tex),
                west=dict(uv=[15, u(r0), 15.5, u(r1)], texture=tex),
                up=dict(uv=[15, 0, 15.5, .5], texture=tex),
                down=dict(uv=[15.5, 10, 16, 10.5], texture=tex))))
    # the handle: a grip bar behind the board held by two posts
    grip = dict(uv=[0, 12, 4, 16], texture=tex)
    post = dict(uv=[4, 12, 8, 16], texture=tex)
    els.append({'from': [-1, -3, z0 - 5], 'to': [1, 3, z0 - 4], 'faces': {f: grip for f in NORMAL}})
    els.append({'from': [-1, 2, z0 - 4], 'to': [1, 3, z0], 'faces': {f: post for f in NORMAL}})
    els.append({'from': [-1, -3, z0 - 4], 'to': [1, -2, z0], 'faces': {f: post for f in NORMAL}})
    return els


def gem_elements(id, i, tex='#gem'):
    """One socket: a small tinted stone set proud of the shield's face."""
    s = SHIELDS[id]
    w = s['w']
    x, y = s['sockets'][i]
    return [{'from': [x - w / 2, 11 - y - 2, 2], 'to': [x - w / 2 + 2, 11 - y, 2.5],
             'faces': {f: dict(uv=[0, 0, 16, 16], texture=tex, tintindex=0) for f in ('south', 'east', 'west', 'up', 'down')}}]


def gem_texture():
    im = Image.new('RGBA', (4, 4))
    for y in range(4):
        for x in range(4):
            v = 255 if x + y <= 1 else 200 if x + y <= 3 else 150
            im.putpixel((x, y), (v, v, v, 255))
    return im


# ------------------------------------------------------------------ sockets on sprites
def socket_spots(frames, base, count):
    """Three-pixel L sockets on body cells that never change between frames (so the gem never
    floats over a string or an arrow), spread apart and close to the middle of the piece."""
    cand = []
    for y in range(15):
        for x in range(15):
            cells = [(x, y), (x + 1, y), (x, y + 1)]
            if not all(base[j][i] not in '.0' for i, j in cells):
                continue
            if not all(len({f.getpixel(c) for f in frames}) == 1 for c in cells):
                continue
            cand.append((abs(x - 7.5) + abs(y - 7.5), x, y))
    for gap in (5, 4, 3, 2):
        chosen = []
        for _, x, y in sorted(cand):
            if all(abs(x - a) + abs(y - b) >= gap for a, b in chosen):
                chosen.append((x, y))
            if len(chosen) == count:
                return chosen
    # thin pieces: settle for two-pixel sockets along the body
    for _, x, y in sorted(cand):
        pass
    raise ValueError(f'no room for {count} sockets')


def thin_spots(frames, base, count):
    """Fallback for slim bows: one or two body pixels per socket."""
    cand = []
    for y in range(16):
        for x in range(16):
            if base[y][x] in '.0':
                continue
            if len({f.getpixel((x, y)) for f in frames}) != 1:
                continue
            cand.append((abs(x - y) * .3 + abs(x + y - 9) * .2, x, y))
    for gap in (5, 4, 3):
        chosen = []
        for _, x, y in sorted(cand):
            if all(abs(x - a) + abs(y - b) >= gap for a, b in chosen):
                chosen.append((x, y))
            if len(chosen) == count:
                return chosen
    raise ValueError('no room')


def mask_image(spot, base):
    x, y = spot
    im = Image.new('RGBA', (16, 16))
    for (i, j), v in [((x, y), 255), ((x + 1, y), 190), ((x, y + 1), 150)]:
        if 0 <= i < 16 and 0 <= j < 16 and base[j][i] not in '.0':
            im.putpixel((i, j), (v, v, v, 255))
    return im


def socket_list(id, count):
    return [dict(type='minecraft:condition', property='minecraft:custom_model_data', index=i,
                 on_true=dict(type='minecraft:model', model=no(f'item/socket_{id}_{i}'),
                              tints=[dict(type='minecraft:custom_model_data', index=i, default=-1)]),
                 on_false=dict(type='minecraft:empty')) for i in range(count)]


def with_sockets(model, id, count, suffix=''):
    return dict(type='minecraft:composite', models=[model] + [
        dict(type='minecraft:condition', property='minecraft:custom_model_data', index=i,
             on_true=dict(type='minecraft:model', model=no(f'item/socket_{id}_{i}{suffix}'),
                          tints=[dict(type='minecraft:custom_model_data', index=i, default=-1)]),
             on_false=dict(type='minecraft:empty')) for i in range(count)])


# ------------------------------------------------------------------ recipes
RECIPES = {
    'reaper_scythe': (['III', '  S', ' S '], dict(I='iron_ingot', S='stick')),
    'sanguine_scythe': ([' B ', 'BRB', ' X '], dict(B=no('bloodstone'), R=no('reaper_scythe'), X=no('ichor'))),
    'gehenite_reaper': ([' G ', 'GRG', ' X '], dict(G=no('gehenite_ingot'), R=no('sanguine_scythe'), X=no('ichor'))),
    'last_night': ([' P ', 'ERE', ' E '], dict(P=no('primordial_core'), E=no('eclipse_shard'), R=no('gehenite_reaper'))),
    'yew_longbow': ([' LX', 'S X', ' LX'], dict(L='spruce_log', S='leather', X='string')),
    'bone_recurve': ([' B ', 'MYM', ' X '], dict(B='bone_block', M=no('moonsteel'), Y=no('yew_longbow'), X=no('ichor'))),
    'gehenite_warbow': ([' G ', 'XYX', ' G '], dict(G=no('gehenite_ingot'), Y=no('bone_recurve'), X=no('ichor'))),
    'starfall_bow': ([' E ', 'EYE', ' P '], dict(E=no('eclipse_shard'), Y=no('gehenite_warbow'), P=no('primordial_core'))),
    'hunters_crossbow': ([' I ', 'SCS', ' N '], dict(I='iron_ingot', S='string', C='crossbow', N=no('silver_shot'))),
    'gehenite_arbalest': ([' G ', 'GHG', ' X '], dict(G=no('gehenite_ingot'), H=no('hunters_crossbow'), X=no('ichor'))),
    'repeating_crossbow': ([' U ', 'IHI', ' X '], dict(U=no('sunstone'), I='iron_ingot', H=no('hunters_crossbow'), X=no('ichor'))),
    'double_barrel': (['II ', 'UFN', ' XP'], dict(I='iron_ingot', U=no('sunstone'), F=no('flintlock_pistol'), N=no('silver_shot'),
                                                   X=no('ichor'), P='dark_oak_planks')),
    'dragonmouth': ([' GB', 'GDG', 'X  '], dict(G=no('gehenite_ingot'), B='blaze_rod', D=no('double_barrel'), X='fire_charge')),
    'flintlock_pistol': (['FII', 'NP '], dict(F='flint', I='iron_ingot', N=no('silver_shot'), P='dark_oak_planks')),
    'pepperbox_revolver': (['IXI', 'IFI', ' U '], dict(I='iron_ingot', X=no('ichor'), F=no('flintlock_pistol'), U=no('sunstone'))),
    'ember_pistol': ([' B ', 'GFG', ' X '], dict(B='blaze_powder', G=no('gehenite_ingot'), F=no('flintlock_pistol'), X=no('ichor'))),
    'eclipse_handcannon': ([' P ', 'EFE', ' E '], dict(P=no('primordial_core'), E=no('eclipse_shard'), F=no('ember_pistol'))),
    'wolfhide_buckler': ([' B ', 'LPL', ' L '], dict(B='bone', L='leather', P='#minecraft:planks')),
    'vesper_aegis': ([' B ', 'ISI', ' X '], dict(B=no('bloodstone'), I='iron_ingot', S='shield', X=no('ichor'))),
    'dawn_pavise': ([' U ', 'GSG', ' X '], dict(U=no('sunstone'), G='gold_ingot', S='shield', X=no('ichor'))),
    'gehenite_bulwark': ([' G ', 'GSG', ' O '], dict(G=no('gehenite_ingot'), S='shield', O='crying_obsidian')),
    'eclipse_ward': ([' E ', 'ESE', ' P '], dict(E=no('eclipse_shard'), S=no('gehenite_bulwark'), P=no('primordial_core'))),
    'skald_roundshield': ([' C ', 'WSW', ' H '], dict(C='copper_ingot', W='#minecraft:planks', S='shield', H='honeycomb')),
}
# registered in Java by Bloodline.java; its item definition comes from tools/lineage.py
JAVA_ITEMS = ['silver_shot']


# ------------------------------------------------------------------ capes
def cape_ramp(hex_, spread=1.0):
    """Six tones around a bloodline colour, hue-shifted warm in the lights and cool in the darks."""
    r, g, b = [c / 255 for c in rgb(hex_)[:3]]
    out = []
    for k, f in enumerate([.22, .4, .62, .82, 1.0, 1.22]):
        f = 1 + (f - 1) * spread
        if f <= 1:
            c = [r * f, g * f, b * (f * .9 + .1 * f ** .5)]
        else:
            t = f - 1
            c = [r + (1 - r) * t * .9, g + (1 - g) * t * .8, b + (1 - b) * t * .6]
        out.append('#%02x%02x%02x' % tuple(max(0, min(255, int(v * 255))) for v in c))
    return out


CAPE = {
    # set: cloth colour, trim ramp, lining colour, style, emblem key
    'vesper': ('#8a1024', 'gold', '#1a0d12', 'velvet', 'bat'),
    'strigoi': ('#4f6a34', 'bone', '#2a2b26', 'rags', 'ribs'),
    'lilin': ('#6a2fc0', 'silver', '#1e1430', 'silk', 'eye'),
    'draugr': ('#7a2a1a', 'pewter', '#1f1d22', 'rags', 'axe'),
    'frost': ('#3f8fc8', 'snow', '#2c3d55', 'fur', 'flake'),
    'moonhowl': ('#7f8ccc', 'snow', '#3a3f5c', 'fur', 'moon'),
    'bloodmaw': ('#a8441a', 'bone', '#3b2418', 'hide', 'claw'),
    'thornhide': ('#3f7a26', 'bark', '#3a2a1a', 'leaf', 'antler'),
    'dawn': ('#efe4c8', 'gold', '#b07a2a', 'silk', 'sun'),
    'gunwarden': ('#6a4426', 'brass', '#2e2118', 'duster', 'pistols'),
    'arcanum': ('#1f8f86', 'parch', '#e8dcbc', 'silk', 'glyph'),
    'nightblade': ('#2c2a5a', 'blood', '#16161c', 'rags', 'crescent'),
    'bjorn': ('#2f6bb8', 'gold', '#4a3524', 'fur', 'algiz'),
}
EMBLEMS = {
    'bat': """
c......c
cc.cc.cc
cccccccc
.cccccc.
..c..c..""",
    'ribs': """
...cc...
.cccccc.
c..cc..c
.cccccc.
c..cc..c
.cccccc.
...cc...""",
    'eye': """
..cccc..
.c....c.
c..dd..c
c..dd..c
.c....c.
..cccc..""",
    'axe': """
.cc.cc.
cccccccc
.cc.cc.
...c...
...c...
...c...
...c...""",
    'flake': """
...c...
.c.c.c.
..ccc..
ccccccc
..ccc..
.c.c.c.
...c...""",
    'moon': """
..ccc...
.cc.....
cc......
cc......
cc......
.cc.....
..ccc...""",
    'claw': """
c..c..c
c..c..c
.c..c..c
.c..c..c
..c..c..
..c..c..""",
    'antler': """
c.c..c.c
c.c..c.c
.cc..cc.
..cccc..
...cc...
...cc...""",
    'sun': """
c..c..c
.c.c.c.
..ccc..
cccdccc
..ccc..
.c.c.c.
c..c..c""",
    'pistols': """
cccc..cccc
cccccccccc
..cc..cc..
..c....c..""",
    'glyph': """
..cccc..
.c.dd.c.
c.d..d.c
cd.cc.dc
cd.cc.dc
c.d..d.c
.c.dd.c.
..cccc..""",
    'algiz': """
c..c..c
c..c..c
.c.c.c.
..ccc..
...c...
...c...
...c...""",
    'crescent': """
..cc....
.cc.....
cc......
cc......
cc......
.cc.....
..cc....""",
}


def cape(set_, eternal):
    cloth_hex, trim_name, lining_hex, style, emblem = CAPE[set_]
    cloth = cape_ramp(cloth_hex)
    trim = RAMPS[trim_name]
    lining = cape_ramp(lining_hex)
    glow = cape_ramp(LINES[set_]['light'])
    rng = random.Random(set_ + ('e' if eternal else ''))
    im = Image.new('RGBA', (64, 32))
    W, H = 10, 16
    outer = [[None] * W for _ in range(H)]
    # cloth with vertical folds, lit from the top-left
    for y in range(H):
        for x in range(W):
            fold = [3, 4, 3, 2, 3, 4, 3, 2, 3, 3][x]
            lv = fold - (y > 11) + (y < 2) * 0
            if style == 'fur' and y < 3:
                lv = None
            if style in ('hide', 'leaf', 'rags') and rng.random() < .12:
                lv = max(1, lv - 1)
            outer[y][x] = ('c', max(0, min(5, lv))) if lv is not None else None
    # fur collar across the shoulders
    if style == 'fur':
        fur = RAMPS['snow'] if set_ == 'frost' else cape_ramp('#c8ccdc')
        for y in range(3):
            for x in range(W):
                outer[y][x] = ('hex', fur[[4, 3, 2][y] + (rng.random() < .3) - (y == 2 and rng.random() < .4)])
    if style == 'duster':     # a split coat with a shoulder cape
        for y in range(4):
            for x in range(W):
                outer[y][x] = ('c', 4 if y == 0 else 3 if x < 9 else 2)
        for x in range(W):
            outer[4][x] = ('c', 1)
        for y in range(10, H):
            outer[y][4] = ('c', 1)
            outer[y][5] = ('c', 1)
    if style == 'leaf':       # overlapping leaves
        for y in range(2, H, 3):
            for x in range((y // 3) % 2, W, 2):
                outer[y][x] = ('c', 4)
    if style == 'silk':       # a sheen down the left fold
        for y in range(H):
            outer[y][1] = ('c', 5 if y < 6 else 4)
    if style == 'hide':       # claw slashes
        for k in range(3):
            for j in range(4):
                x, y = 2 + k * 2 + j // 2, 9 + j
                if x < W:
                    outer[y][x] = ('c', 0)
    # trim: a hem and side borders, thicker and gilded for the Eternal cloak
    hem = 2 if eternal else 1
    if eternal or style in ('silk', 'velvet', 'duster'):
        for y in range(H):
            for x in (0, W - 1):
                if outer[y][x] is not None:
                    outer[y][x] = ('t', 4 if x == 0 else 2)
        for y in range(H - hem, H):
            for x in range(W):
                outer[y][x] = ('t', 4 if y == H - hem else 3)
    # emblem
    if eternal or style in ('velvet', 'silk'):
        rows = grid(EMBLEMS[emblem])
        ew, eh = max(len(r) for r in rows), len(rows)
        ox, oy = (W - ew) // 2, 5 if style != 'fur' else 6
        for j, r in enumerate(rows):
            for i, k in enumerate(r):
                if k == 'c' and 0 <= ox + i < W:
                    outer[oy + j][ox + i] = ('t', 4 if i < ew / 2 else 3) if eternal else ('c', 5)
                if k == 'd' and 0 <= ox + i < W:
                    outer[oy + j][ox + i] = ('g', 4)
        if eternal:            # glowing accents: a clasp at the collar and studs on the hem
            outer[0][2] = ('g', 5)
            outer[0][7] = ('g', 5)
            for x in (2, 5, 8):
                outer[H - 1][x] = ('g', 4)
    # tattered bottoms for rags and hides; the Eternal cloak keeps a clean hem
    holes = set()
    if style in ('rags', 'hide') and not eternal:
        for x in range(W):
            depth = rng.choice([0, 0, 1, 1, 2, 3]) if style == 'rags' else rng.choice([0, 1, 1, 2])
            for k in range(depth):
                holes.add((x, H - 1 - k))
        for _ in range(3 if style == 'rags' else 1):
            holes.add((rng.randrange(1, W - 1), rng.randrange(6, H - 3)))
    if style in ('rags', 'hide') and eternal:
        for x in range(0, W, 3):
            holes.add((x, H - 1))
    tones = dict(c=cloth, t=trim, g=glow)
    for y in range(H):
        for x in range(W):
            if (x, y) in holes:
                continue
            kind, lv = outer[y][x]
            col = lv if kind == 'hex' else tones[kind][lv]
            im.putpixel((1 + x, 1 + y), rgb(col))
            # lining, mirrored: seen from the front of the wearer
            lv2 = 2 + (x % 3 == 0)
            lc = lining[lv2]
            if eternal and (y == H - 1 or x in (0, W - 1)):
                lc = trim[2]
            im.putpixel((12 + (W - 1 - x), 1 + y), rgb(lc))
    # edges of the cloth
    for y in range(H):
        for x0, sx in ((0, 0), (11, W - 1)):
            if (sx, y) not in holes:
                im.putpixel((x0, 1 + y), rgb(cloth[1] if not eternal else trim[2]))
    for x in range(W):
        im.putpixel((1 + x, 0), rgb(cloth[3] if style != 'fur' else '#d8dce6'))
        if (x, H - 1) not in holes:
            im.putpixel((11 + x, 0), rgb(cloth[1] if not eternal else trim[2]))
    return im


def cape_preview(tex, scale=8):
    """The outer face as worn, with a sliver of lining and the side edge."""
    face = tex.crop((1, 1, 11, 17))
    side = tex.crop((0, 1, 1, 17))
    lining = tex.crop((12, 1, 22, 17))
    out = Image.new('RGBA', (24, 16))
    out.alpha_composite(face, (0, 0))
    out.alpha_composite(side, (10, 0))
    out.alpha_composite(lining, (13, 0))
    return out.resize((24 * scale // 2, 16 * scale // 2), Image.NEAREST)


# ------------------------------------------------------------------ main
def main(review=None):
    names = {}
    sheet_rows = []
    gun_ids = [a[0] for a in ARMS if a[2] in ('shotgun', 'pistol')]
    out_icons = {}
    pulls = {}
    shield_views = {}
    for id, title, family, tier in ARMS:
        names['item.noctis.' + id] = title
        n = sockets_for(tier)
        if family == 'scythe':
            im = scythe(id)
            save_png('item/' + id, im)
            base = pad(SCYTHES[id][0])
            spots = socket_spots([im], base, n)
            for i, sp in enumerate(spots):
                save_png(f'item/socket_{id}_{i}', mask_image(sp, base))
                put(A / f'models/item/socket_{id}_{i}.json', dict(parent=no('item/' + id), textures=dict(layer0=no(f'item/socket_{id}_{i}'))))
            put(A / f'models/item/{id}.json', dict(parent='minecraft:item/handheld', textures=dict(layer0=no('item/' + id))))
            put(A / f'items/{id}.json', dict(model=with_sockets(dict(type='minecraft:model', model=no('item/' + id)), id, n)))
            out_icons[id] = im
        elif family == 'bow':
            frames, base = bow(id)
            for k, im in enumerate(frames):
                save_png('item/' + id + ('' if k == 0 else f'_pulling_{k - 1}'), im)
            try:
                spots = socket_spots(frames, base, n)
                masks = [mask_image(sp, base) for sp in spots]
            except ValueError:
                spots = thin_spots(frames, base, n)
                masks = []
                for x, y in spots:
                    m = Image.new('RGBA', (16, 16))
                    m.putpixel((x, y), (255, 255, 255, 255))
                    masks.append(m)
            for i, m in enumerate(masks):
                save_png(f'item/socket_{id}_{i}', m)
                put(A / f'models/item/socket_{id}_{i}.json', dict(parent=no('item/' + id), textures=dict(layer0=no(f'item/socket_{id}_{i}'))))
            v = vanilla('models/item/bow.json')
            put(A / f'models/item/{id}.json', dict(parent='minecraft:item/generated', textures=dict(layer0=no('item/' + id)), display=v['display']))
            for k in range(3):
                put(A / f'models/item/{id}_pulling_{k}.json', dict(parent=no('item/' + id), textures=dict(layer0=no(f'item/{id}_pulling_{k}'))))
            # vanilla items/bow.json, with the sockets composited into every state
            spec = vanilla('items/bow.json')['model']

            def swap(node):
                if isinstance(node, dict):
                    if node.get('type') == 'minecraft:model':
                        m = node['model'].replace('minecraft:item/bow', no('item/' + id))
                        return with_sockets(dict(type='minecraft:model', model=m), id, n)
                    return {k: swap(v2) for k, v2 in node.items()}
                if isinstance(node, list):
                    return [swap(x) for x in node]
                return node
            put(A / f'items/{id}.json', dict(model=swap(spec)))
            out_icons[id] = frames[0]
            pulls[id] = frames
        elif family == 'crossbow':
            frames, base = crossbow(id)
            for state, im in frames.items():
                save_png(f'item/{id}_{state}', im)
            spots = socket_spots(list(frames.values()), base, n)
            for i, sp in enumerate(spots):
                save_png(f'item/socket_{id}_{i}', mask_image(sp, base))
                put(A / f'models/item/socket_{id}_{i}.json', dict(parent=no('item/' + id), textures=dict(layer0=no(f'item/socket_{id}_{i}'))))
            v = vanilla('models/item/crossbow.json')
            put(A / f'models/item/{id}.json', dict(parent='minecraft:item/generated', textures=dict(layer0=no(f'item/{id}_standby')), display=v['display']))
            for state in XSTATES[1:]:
                put(A / f'models/item/{id}_{state}.json', dict(parent=no('item/' + id), textures=dict(layer0=no(f'item/{id}_{state}'))))
            spec = vanilla('items/crossbow.json')['model']

            def swap(node):
                if isinstance(node, dict):
                    if node.get('type') == 'minecraft:model':
                        m = node['model'].replace('minecraft:item/crossbow', no('item/' + id))
                        return with_sockets(dict(type='minecraft:model', model=m), id, n)
                    return {k: swap(v2) for k, v2 in node.items()}
                if isinstance(node, list):
                    return [swap(x) for x in node]
                return node
            put(A / f'items/{id}.json', dict(model=swap(spec)))
            out_icons[id] = frames['standby']
            pulls[id] = list(frames.values())
        elif family in ('shotgun', 'pistol'):
            im = firearm(id)
            save_png('item/' + id, im)
            base = ring(pad(GUNS[id][0]), corners=False)
            spots = socket_spots([im], base, n)
            for i, sp in enumerate(spots):
                save_png(f'item/socket_{id}_{i}', mask_image(sp, base))
                put(A / f'models/item/socket_{id}_{i}.json', dict(parent=no('item/' + id), textures=dict(layer0=no(f'item/socket_{id}_{i}'))))
            put(A / f'models/item/{id}.json', dict(parent='minecraft:item/generated', textures=dict(layer0=no('item/' + id)), display=GUN_DISPLAY))
            put(A / f'items/{id}.json', dict(model=with_sockets(dict(type='minecraft:model', model=no('item/' + id)), id, n)))
            out_icons[id] = im
        else:   # shield
            tex = shield_textures(id)
            save_png('item/shield/' + id, tex)
            v, vb = vanilla('models/item/shield.json'), vanilla('models/item/shield_blocking.json')
            textures = dict(shield=no('item/shield/' + id), particle=no('item/shield/' + id))
            put(A / f'models/item/{id}.json', dict(gui_light='front', textures=textures, elements=shield_elements(id), display=v['display']))
            put(A / f'models/item/{id}_blocking.json', dict(parent=no('item/' + id), display=vb['display']))
            for i in range(n):
                gt = dict(gem=no('item/shield/socket_gem'), particle=no('item/shield/' + id))
                put(A / f'models/item/socket_{id}_{i}.json', dict(parent=no('item/' + id), textures=gt, elements=gem_elements(id, i)))
                put(A / f'models/item/socket_{id}_{i}_blocking.json', dict(parent=no(f'item/{id}_blocking'), textures=gt, elements=gem_elements(id, i)))
            put(A / f'items/{id}.json', dict(model=dict(
                type='minecraft:condition', property='minecraft:using_item',
                on_false=with_sockets(dict(type='minecraft:model', model=no('item/' + id)), id, n),
                on_true=with_sockets(dict(type='minecraft:model', model=no(f'item/{id}_blocking')), id, n, '_blocking'))))
            els = shield_elements(id)
            gems = sum((gem_elements(id, i) for i in range(n)), [])
            tx = {'#shield': tex, '#gem': gem_texture()}
            gui = render(els + gems, tx, v['display']['gui'], size=96, tint=(170, 60, 255))
            C = dict(translation=[4.8, 4.8, 0], scale=[.6] * 3)
            front = render(els, tx, dict(rotation=[0, 0, 0], **C), size=96)
            backv = render(els, tx, dict(rotation=[0, 180, 0], translation=[-4.8, 4.8, 0], scale=[.6] * 3), size=96)
            side = render(els, tx, dict(rotation=[10, 120, 0], translation=[0, 4.8, 0], scale=[.6] * 3), size=96)
            out_icons[id] = gui
            shield_views[id] = [('gui', gui), ('front', front), ('back', backv), ('edge', side), ('texture', tex)]
    save_png('item/shield/socket_gem', gem_texture())

    # recipes
    for id, (pattern, key) in RECIPES.items():
        shaped('armory', id, pattern, key)
    check_recipes('armory', JAVA_ITEMS + [a[0] for a in ARMS])
    assert set(RECIPES) == {a[0] for a in ARMS}

    # enchanting tables and anvils treat them like their vanilla kin
    tag('item', 'enchantable/bow', [a[0] for a in ARMS if a[2] == 'bow'])
    tag('item', 'enchantable/crossbow', [a[0] for a in ARMS if a[2] == 'crossbow'])
    tag('item', 'enchantable/durability', [a[0] for a in ARMS])
    for t in ('enchantable/sword', 'enchantable/sharp_weapon', 'enchantable/weapon', 'enchantable/fire_aspect'):
        tag('item', t, [a[0] for a in ARMS if a[2] == 'scythe'])

    # capes
    capes = {}
    for s in CAPE:
        for eternal in (False, True):
            name = s + ('_eternal' if eternal else '')
            im = cape(s, eternal)
            p = TEX / 'entity/cape' / (name + '.png')
            p.parent.mkdir(parents=True, exist_ok=True)
            im.save(p)
            capes[name] = im

    import re
    java = (RES.parent / 'java/br/noctis/Armory.java').read_text(encoding='utf8')
    found = {(m[0], m[1], int(m[2])) for m in re.findall(r'new Arm\("(\w+)", "([^"]+)", Family\.\w+, [^,]+, [^,]+, [^,]+, (\d)', java)}
    assert found == {(a[0], a[1], a[3]) for a in ARMS}, found ^ {(a[0], a[1], a[3]) for a in ARMS}
    merge_lang(names)

    # ---- gallery
    V = lambda n: vanilla(f'textures/item/{n}.png')
    vshield = vanilla_shield()
    rows = [('vanilla', [('iron_hoe', V('iron_hoe')), ('netherite_hoe', V('netherite_hoe')), ('bow', V('bow')),
                         ('bow_pulling_2', V('bow_pulling_2')), ('crossbow', V('crossbow_standby')),
                         ('crossbow_arrow', V('crossbow_arrow')), ('crossbow_firework', V('crossbow_firework')),
                         ('iron_sword', V('iron_sword')), ('shield (gui)', vshield)])]
    rows.append(('scythes', [(a[0], out_icons[a[0]]) for a in ARMS if a[2] == 'scythe']))
    for id in [a[0] for a in ARMS if a[2] == 'bow']:
        rows.append((id, [(n, f) for n, f in zip(['standby', 'pulling_0', 'pulling_1', 'pulling_2'], pulls[id])]))
    for id in [a[0] for a in ARMS if a[2] == 'crossbow']:
        rows.append((id, list(zip(XSTATES, pulls[id]))))
    rows.append(('firearms', [(i, out_icons[i]) for i in gun_ids]))
    for id in [a[0] for a in ARMS if a[2] == 'shield']:
        rows.append((id, shield_views[id]))
    board('Noctis 0.3 - Armory (vanilla comparison on top; shields rendered from their models)', rows, GALLERY / 'armory-0.3.png')
    crows = [('vanilla cape', [('layout', vanilla_cape_hint())])]
    for s in CAPE:
        crows.append((s, [('ascendant', cape_preview(capes[s])), ('eternal', cape_preview(capes[s + '_eternal'])),
                          ('texture', capes[s].crop((0, 0, 22, 17))), ('eternal tex', capes[s + '_eternal'].crop((0, 0, 22, 17)))]))
    board('Noctis 0.3 - Bloodline capes (outer face, edge and lining; textures at 64x32 layout)', crows, GALLERY / 'capes-0.3.png')
    if review:
        review = Path(review)
        review.mkdir(parents=True, exist_ok=True)
        icons = list(out_icons.items())
        board('armory icons', [('vanilla', rows[0][1])] + [(str(i), icons[i:i + 6]) for i in range(0, len(icons), 6)],
              review / 'armory_icons.png', scale=8)
    print(f'armory ok: {len(ARMS)} weapons, {len(capes)} capes')


def vanilla_shield():
    """The vanilla shield drawn by the same renderer, for scale and angle."""
    tex = vanilla('textures/entity/shield/shield_base_nopattern.png')
    big = Image.new('RGBA', (64, 64))
    big.alpha_composite(tex)
    # plate 12x22x1 at uv 0,0 and handle 2x6x6 at uv 26,0, in a 64 px sheet (uv / 4)
    q = lambda *v: [c / 4 for c in v]
    els = [{'from': [-6, -11, 1], 'to': [6, 11, 2], 'faces': {
        'south': dict(uv=q(1, 1, 13, 23), texture='#t'), 'north': dict(uv=q(14, 1, 26, 23), texture='#t'),
        'east': dict(uv=q(0, 1, 1, 23), texture='#t'), 'west': dict(uv=q(13, 1, 14, 23), texture='#t'),
        'up': dict(uv=q(1, 0, 13, 1), texture='#t'), 'down': dict(uv=q(13, 0, 25, 1), texture='#t')}},
        {'from': [-1, -3, -5], 'to': [1, 3, 1], 'faces': {f: dict(uv=q(32, 6, 34, 12), texture='#t') for f in NORMAL}}]
    return render(els, {'#t': big}, vanilla('models/item/shield.json')['display']['gui'], size=96)


def vanilla_cape_hint():
    """Where the cape lives in a 64x32 texture: outer face, lining and edges."""
    im = Image.new('RGBA', (22, 17))
    for x in range(1, 11):
        im.putpixel((x, 0), (200, 200, 200, 255))
        im.putpixel((x + 10, 0), (120, 120, 120, 255))
    for y in range(1, 17):
        im.putpixel((0, y), (90, 90, 90, 255))
        im.putpixel((11, y), (90, 90, 90, 255))
        for x in range(1, 11):
            im.putpixel((x, y), (200, 40, 40, 255))
            im.putpixel((x + 11, y), (40, 40, 200, 255))
    return im


if __name__ == '__main__':
    main(sys.argv[sys.argv.index('--review') + 1] if '--review' in sys.argv else None)
