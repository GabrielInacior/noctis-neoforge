"""3D held models for every Noctis weapon. Run from the project root after every other generator:

    python tools/held.py            rebuild models, textures and item definitions
    python tools/held.py --gallery  also render the review gallery to docs/gallery/held-weapons-0.3.png

The inventory, ground, item frame and shelf keep the 2D icon; hands, head and every other context
use an element model built here. Each weapon is painted as pixel art on one or more depth
canvases: every pixel carries a colour and its own front and back depth, so blades are thin at the
edge and thick at the spine, grips are square, gems stand proud of their settings. Runs of pixels
with the same depth become cuboids whose faces map straight onto the painted pixels (1 texel per
model unit, the vanilla item scale), and the sides of each cuboid sample the pixel at that edge.
A few round or boxy parts (cylinders, books, barrels) are explicit cuboids on painted swatches.

Display transforms reuse vanilla's numbers: each model is authored upright (or side-on for guns)
and a pre-rotation maps it onto the vanilla sprite's diagonal, so a blade sits in the hand exactly
where the iron sword sits, a bow where the bow sits, a crossbow where the crossbow sits.

Item definitions are wrapped, idempotently: the 2D tree stays for gui/ground/fixed/on_shelf and a
3D copy, with the bow and crossbow conditions kept and socket gems as tinted 3D studs, is the
fallback. Uses Pillow only.
"""
import copy
import json
import math
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atelier import RAMPS, RES, mix, ramp, rgb  # noqa: E402
from sprites import GEHENA, LEAD, LOOK, PACT_OF, SETS_ALL, TIERS, kit, lift  # noqa: E402

A = RES / 'assets/noctis'
ROOT = Path(__file__).resolve().parents[1]
FLAT = ['gui', 'ground', 'fixed', 'on_shelf']


# =================================================================== maths
def rx(a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return [[1, 0, 0], [0, c, -s], [0, s, c]]


def ry(a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return [[c, 0, s], [0, 1, 0], [-s, 0, c]]


def rz(a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return [[c, -s, 0], [s, c, 0], [0, 0, 1]]


def mm(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def mv(a, v):
    return [sum(a[i][k] * v[k] for k in range(3)) for i in range(3)]


def euler(e):
    """Minecraft display rotation: Quaternionf.rotationXYZ, i.e. Rx * Ry * Rz."""
    return mm(mm(rx(e[0]), ry(e[1])), rz(e[2]))


def uneuler(m):
    b = math.degrees(math.asin(max(-1, min(1, m[0][2]))))
    if abs(m[0][2]) < 0.9999:
        a = math.degrees(math.atan2(-m[1][2], m[2][2]))
        c = math.degrees(math.atan2(-m[0][1], m[0][0]))
    else:
        a = math.degrees(math.atan2(m[2][1], m[1][1]))
        c = 0.0
    return [a, b, c]


def r3(v):
    return [round(x, 3) + 0.0 for x in v]


# =================================================================== colour helpers
def tone(name, level):
    r = ramp(name)
    return rgb(r[max(0, min(5, level))])


def blend(c, d, t):
    return tuple(round(c[i] + (d[i] - c[i]) * t) for i in range(3)) + (255,)


# =================================================================== depth canvas
class Canvas:
    """A pixel-art sheet where every pixel also has a depth range (z0, z1) around the plane."""

    def __init__(self, w, h, name='main'):
        self.w, self.h, self.name = w, h, name
        self.col, self.dep, self.mat, self.glow = {}, {}, {}, {}

    def put(self, x, y, colour, depth, mat='solid', glow=0):
        if not (0 <= x < self.w and 0 <= y < self.h):
            return
        if isinstance(depth, (int, float)):
            depth = (-depth, depth)
        self.col[x, y] = colour if len(colour) == 4 else tuple(colour) + (255,)
        self.dep[x, y] = depth
        self.mat[x, y] = mat
        self.glow[x, y] = glow

    def clear(self, x, y):
        for d in (self.col, self.dep, self.mat, self.glow):
            d.pop((x, y), None)

    def has(self, x, y):
        return (x, y) in self.col

    def recolour(self, x, y, colour):
        if (x, y) in self.col:
            self.col[x, y] = colour if len(colour) == 4 else tuple(colour) + (255,)

    def bounds(self):
        xs = [p[0] for p in self.col]
        ys = [p[1] for p in self.col]
        return min(xs), min(ys), max(xs) + 1, max(ys) + 1

    def image(self):
        im = Image.new('RGBA', (self.w, self.h))
        for (x, y), c in self.col.items():
            im.putpixel((x, y), c)
        return im

    def stamp(self, rows, x0, y0, legend, flip=False):
        """Paint a character grid. legend maps char -> (colour, depth, mat, glow) or a callable."""
        rows = [r for r in rows.strip('\n').split('\n')] if isinstance(rows, str) else rows
        width = max(len(r) for r in rows)
        for j, row in enumerate(rows):
            row = row.ljust(width, '.')
            if flip:
                row = row[::-1]
            for i, k in enumerate(row):
                if k in '. ':
                    continue
                if k == ',':
                    self.clear(x0 + i, y0 + j)
                    continue
                spec = legend[k]
                if callable(spec):
                    spec = spec(x0 + i, y0 + j)
                spec = tuple(spec) + (('solid', 0) if len(spec) == 2 else (0,) if len(spec) == 3 else ())
                colour, depth, mat, glow = spec
                self.put(x0 + i, y0 + j, colour, depth, mat, glow)

    def bevel(self, mat, depths, keep=None):
        """Give pixels of one material a depth by their distance to empty space: edges thin."""
        cells = [p for p, m in self.mat.items() if m == mat]
        for (x, y) in cells:
            d = 0
            while d < len(depths) - 1:
                r = d + 1
                if all(self.has(x + i, y + j) for i, j in ((r, 0), (-r, 0), (0, r), (0, -r))):
                    d += 1
                else:
                    break
            z = depths[d]
            if keep and (x, y) in keep:
                continue
            self.dep[x, y] = (-z, z) if isinstance(z, (int, float)) else z


# =================================================================== model assembly
class Model:
    """Elements, one texture atlas and a few extra cuboids, in Minecraft model units."""

    def __init__(self, size=64):
        self.size = size
        self.layers = []      # (canvas, ox, oy, zc, plane)
        self.boxes = []       # explicit cuboids
        self.images = {}      # name -> (Image, x, y) placed on the atlas
        self.swatches = {}
        self.anim = None      # optional callable(frame index, atlas image) -> image

    def layer(self, canvas, ox, oy, zc=8.0, plane='xy', rot=None):
        """Place a canvas. plane 'xy': top-left pixel corner at model (ox, oy), extruded along z
        around zc. 'zy': canvas x runs along +z from z = ox, rows down from y = oy, extruded along x
        around zc. 'xz': a top view, canvas x along +x from ox, rows along +z from oy, extruded
        along y around zc. rot: element rotation dict applied to every element of the layer."""
        self.layers.append((canvas, ox, oy, zc, plane, rot))
        return self

    def box(self, frm, to, faces, glow=0, rot=None, shade=True):
        """faces: dict face -> colour tuple, or (image name, u0, v0, u1, v1) in that image's pixels."""
        self.boxes.append(dict(frm=frm, to=to, faces=faces, glow=glow, rot=rot, shade=shade))
        return self


def pack(model):
    """Place every canvas (cropped to its pixels) and image on a square atlas, then a row of
    colour swatches. Returns the atlas and, per canvas, the offset from canvas to atlas pixels."""
    S = model.size
    items = []
    seen = {}
    for c, *_ in model.layers:
        if id(c) not in seen and c.col:
            seen[id(c)] = c
            x0, y0, x1, y1 = c.bounds()
            items.append(('canvas', id(c), x1 - x0, y1 - y0, (x0, y0, x1, y1)))
    for name, im in model.images.items():
        items.append(('image', name, im.width, im.height, None))
    items.sort(key=lambda t: (-t[3], -t[2]))
    place = {}
    shelves = []                       # [y, height, next x]
    bottom = 0
    for kind, key, w, h, box in items:
        for sh in shelves:
            if sh[2] + w <= S and h <= sh[1]:
                x, y = sh[2], sh[0]
                sh[2] += w
                break
        else:
            x, y = 0, bottom
            shelves.append([bottom, h, w])
            bottom += h
        place[(kind, key)] = (x, y, box)
    colours = []
    for b in model.boxes:
        for f in b['faces'].values():
            if isinstance(f, tuple) and len(f) in (3, 4) and not isinstance(f[0], str):
                c = f if len(f) == 4 else f + (255,)
                if c not in colours:
                    colours.append(c)
    sw = {}
    sx, sy = 0, bottom
    for c in colours:
        if sx >= S:
            sx, sy = 0, sy + 1
        sw[c] = (sx, sy)
        sx += 1
    assert bottom <= S and (not colours or sy < S), f'atlas overflow ({bottom}, {sy}) in {S}'
    im = Image.new('RGBA', (S, S))
    out = {}
    for (kind, key), (x, y, box) in place.items():
        if kind == 'canvas':
            im.alpha_composite(seen[key].image().crop(box), (x, y))
            out[('canvas', key)] = (x - box[0], y - box[1])
        else:
            im.alpha_composite(model.images[key], (x, y))
            out[('image', key)] = (x, y)
    for c, (x, y) in sw.items():
        im.putpixel((x, y), c)
    return im, out, sw, seen


def mesh(canvas):
    """Greedy rectangles of pixels sharing depth and glow."""
    left = set(canvas.col)
    rects = []
    for y in range(canvas.h):
        for x in range(canvas.w):
            if (x, y) not in left:
                continue
            key = (canvas.dep[x, y], canvas.glow[x, y])
            x1 = x
            while (x1 + 1, y) in left and (canvas.dep[x1 + 1, y], canvas.glow[x1 + 1, y]) == key:
                x1 += 1
            y1 = y
            while all((i, y1 + 1) in left and (canvas.dep[i, y1 + 1], canvas.glow[i, y1 + 1]) == key
                      for i in range(x, x1 + 1)):
                y1 += 1
            for j in range(y, y1 + 1):
                for i in range(x, x1 + 1):
                    left.discard((i, j))
            rects.append((x, y, x1 + 1, y1 + 1, key[0], key[1]))
    return rects


def covers(canvas, x, y, z0, z1):
    """Does the neighbour pixel (x, y) hide a side face spanning z0..z1?"""
    if (x, y) not in canvas.dep:
        return False
    a, b = canvas.dep[x, y]
    return a <= z0 + 1e-6 and b >= z1 - 1e-6


def elements(model, packed=None):
    atlas, place, sw, seen = packed or pack(model)
    S = model.size
    k = 16.0 / S
    out = []

    def uv(u0, v0, u1, v1):
        return [round(u0 * k, 4), round(v0 * k, 4), round(u1 * k, 4), round(v1 * k, 4)]

    for canvas, ox, oy, zc, plane, rot in model.layers:
        if not canvas.col:
            continue
        px, py = place[('canvas', id(canvas))]
        for (x0, y0, x1, y1, (z0, z1), glow) in mesh(canvas):
            front = uv(px + x0, py + y0, px + x1, py + y1)
            back = uv(px + x1, py + y0, px + x0, py + y1)
            top = bot = left = right = None
            if any(not covers(canvas, i, y0 - 1, z0, z1) for i in range(x0, x1)):
                top = (px + x0, py + y0, px + x1, py + y0 + 1)
            if any(not covers(canvas, i, y1, z0, z1) for i in range(x0, x1)):
                bot = (px + x0, py + y1 - 1, px + x1, py + y1)
            if any(not covers(canvas, x0 - 1, j, z0, z1) for j in range(y0, y1)):
                left = (px + x0, py + y0, px + x0 + 1, py + y1)
            if any(not covers(canvas, x1, j, z0, z1) for j in range(y0, y1)):
                right = (px + x1 - 1, py + y0, px + x1, py + y1)
            faces = {}
            if plane == 'xy':
                frm, to = [ox + x0, oy - y1, zc + z0], [ox + x1, oy - y0, zc + z1]
                faces['south'], faces['north'] = (front, 0), (back, 0)
                if top: faces['up'] = (uv(*top), 0)
                if bot: faces['down'] = (uv(*bot), 0)
                if left: faces['west'] = (uv(*left), 0)
                if right: faces['east'] = (uv(*right), 0)
            elif plane == 'zy':
                frm, to = [zc + z0, oy - y1, ox + x0], [zc + z1, oy - y0, ox + x1]
                faces['west'], faces['east'] = (front, 0), (back, 0)
                if top: faces['up'] = (uv(*top), 90)
                if bot: faces['down'] = (uv(*bot), 270)
                if left: faces['north'] = (uv(*left), 0)
                if right: faces['south'] = (uv(*right), 0)
            else:   # xz: canvas rows run along +z, seen from above
                frm, to = [ox + x0, zc + z0, oy + y0], [ox + x1, zc + z1, oy + y1]
                faces['up'] = (front, 0)
                faces['down'] = (uv(px + x0, py + y1, px + x1, py + y0), 0)
                if top: faces['north'] = (uv(top[2], top[1], top[0], top[3]), 0)
                if bot: faces['south'] = (uv(*bot), 0)
                if left: faces['west'] = (uv(*left), 270)
                if right: faces['east'] = (uv(*right), 90)
            el = dict(**{'from': r3(frm), 'to': r3(to)}, faces={})
            for f, (u, r) in faces.items():
                el['faces'][f] = dict(uv=u, texture='#t', **({'rotation': r} if r else {}))
            if rot:
                el['rotation'] = rot
            if glow:
                el['light_emission'] = glow
            out.append(el)
    for b in model.boxes:
        el = dict(**{'from': r3(b['frm']), 'to': r3(b['to'])}, faces={})
        for f, spec in b['faces'].items():
            if isinstance(spec[0], str):
                name, u0, v0, u1, v1 = spec
                ix, iy = place[('image', name)]
                el['faces'][f] = dict(uv=uv(ix + u0, iy + v0, ix + u1, iy + v1), texture='#t')
            else:
                c = spec if len(spec) == 4 else tuple(spec) + (255,)
                sx, sy = sw[c]
                el['faces'][f] = dict(uv=uv(sx + .25, sy + .25, sx + .75, sy + .75), texture='#t')
        if b['rot']:
            el['rotation'] = b['rot']
        if b['glow']:
            el['light_emission'] = b['glow']
        if not b['shade']:
            el['shade'] = False
        out.append(el)
    for el in out:
        for v in el['from'] + el['to']:
            assert -16 <= v <= 32, ('element out of range', el['from'], el['to'])
    return out, atlas


# =================================================================== display transforms
# Vanilla reference transforms and where the reference sprite is held.
HANDHELD = {
    'thirdperson_righthand': ([0, -90, 55], [0, 4.0, 0.5], 0.85),
    'thirdperson_lefthand': ([0, 90, -55], [0, 4.0, 0.5], 0.85),
    'firstperson_righthand': ([0, -90, 25], [1.13, 3.2, 1.13], 0.68),
    'firstperson_lefthand': ([0, 90, -25], [1.13, 3.2, 1.13], 0.68),
    'head': ([0, 180, 0], [0, 13, 7], 1.0),
    'gui': ([0, 0, 0], [0, 0, 0], 1.0),
    'ground': ([0, 0, 0], [0, 2, 0], 0.5),
    'fixed': ([0, 180, 0], [0, 0, 0], 1.0),
}
BOW = dict(HANDHELD, **{
    'thirdperson_righthand': ([-80, 260, -40], [-1, -2, 2.5], 0.9),
    'thirdperson_lefthand': ([-80, -280, 40], [-1, -2, 2.5], 0.9),
})
CROSSBOW = dict(HANDHELD, **{
    'thirdperson_righthand': ([-90, 0, -60], [2, 0.1, -3], 0.9),
    'thirdperson_lefthand': ([-90, 0, 30], [2, 0.1, -3], 0.9),
    'firstperson_righthand': ([-90, 0, -55], [1.13, 3.2, 1.13], 0.68),
    'firstperson_lefthand': ([-90, 0, 35], [1.13, 3.2, 1.13], 0.68),
})


def compose(ref, grip_v, q, grip_m, k=1.0, tweak=None):
    """Display block that holds a model by grip_m (model orientation q) where the vanilla sprite
    is held by grip_v under the reference transforms.

    The grip lands where vanilla's grip lands: world = T + R s (grip_v - 8) + W R s k Q (v - grip_m).
    tweak maps a right-hand context to (W euler, extra translation, extra scale); W turns the
    weapon about its grip in the hand's frame. Left hands get the mirrored tweak.
    """
    out = {}
    for ctx, (rot, tr, s) in ref.items():
        left = ctx.endswith('lefthand')
        if left:   # the game negates x translation and y/z rotation for left hands
            rot, tr = [rot[0], -rot[1], -rot[2]], [-tr[0], tr[1], tr[2]]
        R = euler(rot)
        W, t, ks = [[1, 0, 0], [0, 1, 0], [0, 0, 1]], [0, 0, 0], 1.0
        key = ctx.replace('lefthand', 'righthand')
        if tweak and key in tweak:
            w, t, ks = tweak[key]
            if left:
                w, t = [w[0], -w[1], -w[2]], [-t[0], t[1], t[2]]
            W = euler(w)
        Rn = mm(mm(W, R), q)
        sc = s * k * ks
        g = mv(R, [grip_v[i] - 8 for i in range(3)])
        m = mv(Rn, [grip_m[i] - 8 for i in range(3)])
        T = [tr[i] + t[i] + s * g[i] - sc * m[i] for i in range(3)]
        e = uneuler(Rn)
        if left:
            e, T = [e[0], -e[1], -e[2]], [-T[0], T[1], T[2]]
        out[ctx] = dict(rotation=r3(e), translation=r3(T), scale=r3([sc] * 3))
    return out


# =================================================================== json helpers
def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=1))


def read(path):
    return json.loads(Path(path).read_text(encoding='utf8'))


def no(x):
    return 'noctis:' + x


# =================================================================== review renderer
# A small software renderer that bakes element models the way FaceBakery does, applies display
# transforms, the player's arm chain (third person) or the first-person hand offset, and lights
# faces with the two entity light directions. Used only for --gallery and reviews.
FACE_VERTS = {
    'down': [(0, 0, 1), (0, 0, 0), (1, 0, 0), (1, 0, 1)],
    'up': [(0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)],
    'north': [(1, 1, 0), (1, 0, 0), (0, 0, 0), (0, 1, 0)],
    'south': [(0, 1, 1), (0, 0, 1), (1, 0, 1), (1, 1, 1)],
    'west': [(0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)],
    'east': [(1, 1, 1), (1, 0, 1), (1, 0, 0), (1, 1, 0)],
}


def m4(r=None, t=(0, 0, 0)):
    r = r or [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    return [r[0] + [t[0]], r[1] + [t[1]], r[2] + [t[2]], [0, 0, 0, 1]]


def m4s(s):
    s = s if isinstance(s, (list, tuple)) else (s, s, s)
    return [[s[0], 0, 0, 0], [0, s[1], 0, 0], [0, 0, s[2], 0], [0, 0, 0, 1]]


def m4m(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def m4v(a, v):
    return [a[i][0] * v[0] + a[i][1] * v[1] + a[i][2] * v[2] + a[i][3] for i in range(3)]


def chain(*ms):
    out = m4()
    for m in ms:
        out = m4m(out, m)
    return out


def default_uv(f, a, b):
    return {'down': [a[0], 16 - b[2], b[0], 16 - a[2]], 'up': [a[0], a[2], b[0], b[2]],
            'north': [16 - b[0], 16 - b[1], 16 - a[0], 16 - a[1]], 'south': [a[0], 16 - b[1], b[0], 16 - a[1]],
            'west': [a[2], 16 - b[1], b[2], 16 - a[1]], 'east': [16 - b[2], 16 - b[1], 16 - a[2], 16 - a[1]]}[f]


def bake(model, textures):
    """Quads in model pixels: (4 positions, 4 uvs, texture image, glow, tint)."""
    quads = []
    for el in model['elements']:
        a, b = el['from'], el['to']
        rot = el.get('rotation')
        R = None
        if rot:
            if 'axis' in rot:
                R = {'x': rx, 'y': ry, 'z': rz}[rot['axis']](rot['angle'])
            else:
                R = mm(mm(rz(rot.get('z', 0)), ry(rot.get('y', 0))), rx(rot.get('x', 0)))
            if rot.get('rescale'):
                sc = []
                for ax in range(3):
                    v = [R[i][ax] for i in range(3)]
                    sc.append(1 / max(abs(x) for x in v))
                R = [[R[i][j] * sc[j] for j in range(3)] for i in range(3)]
            o = rot.get('origin', [8, 8, 8])
        for f, face in el['faces'].items():
            uv = face.get('uv') or default_uv(f, a, b)
            corners = [(uv[0], uv[1]), (uv[0], uv[3]), (uv[2], uv[3]), (uv[2], uv[1])]
            shift = face.get('rotation', 0) // 90
            pos, uvs = [], []
            for i, (cx, cy, cz) in enumerate(FACE_VERTS[f]):
                p = [b[0] if cx else a[0], b[1] if cy else a[1], b[2] if cz else a[2]]
                if R:
                    q = mv(R, [p[k] - o[k] for k in range(3)])
                    p = [q[k] + o[k] for k in range(3)]
                pos.append(p)
                uvs.append(corners[(i + shift) % 4])
            tex = textures[face['texture'].lstrip('#')]
            quads.append((pos, uvs, tex, el.get('light_emission', 0), face.get('tintindex', -1)))
    return quads


def sprite_quads(img):
    """Vanilla item/generated: a one-pixel-thick extrusion of the sprite."""
    model = {'elements': []}
    w, h = img.size
    s = 16 / w
    for y in range(h):
        for x in range(w):
            if img.getpixel((x, y))[3] < 128:
                continue
            faces = {}
            u = [x * s, y * s, (x + 1) * s, (y + 1) * s]
            faces['south'] = dict(uv=u, texture='#l')
            faces['north'] = dict(uv=[u[2], u[1], u[0], u[3]], texture='#l')
            for f, (i, j) in {'west': (-1, 0), 'east': (1, 0), 'up': (0, -1), 'down': (0, 1)}.items():
                xx, yy = x + i, y + j
                if not (0 <= xx < w and 0 <= yy < h) or img.getpixel((xx, yy))[3] < 128:
                    faces[f] = dict(uv=u, texture='#l')
            model['elements'].append({'from': [x * s, 16 - (y + 1) * s, 7.5], 'to': [(x + 1) * s, 16 - y * s, 8.5],
                                      'faces': faces})
    return bake(model, {'l': img})


def display_matrix(d, left=False):
    rot, tr, sc = d.get('rotation', [0, 0, 0]), d.get('translation', [0, 0, 0]), d.get('scale', [1, 1, 1])
    if left:
        rot, tr = [rot[0], -rot[1], -rot[2]], [-tr[0], tr[1], tr[2]]
    return chain(m4(None, [t / 16 for t in tr]), m4(euler(rot)), m4s(sc), m4(None, (-.5, -.5, -.5)), m4s(1 / 16))


LIGHT0 = [0.2, 1.0, -0.7]
LIGHT1 = [-0.2, 1.0, 0.7]


def norm(v):
    n = math.sqrt(sum(x * x for x in v)) or 1
    return [x / n for x in v]


class Scene:
    def __init__(self, w, h, eye, target, fov=70, bg=(46, 44, 56), ortho=None, up=(0, 1, 0)):
        self.w, self.h, self.fov, self.ortho = w, h, fov, ortho
        self.img = Image.new('RGBA', (w, h), bg + (255,))
        self.px = self.img.load()
        self.z = [[1e9] * w for _ in range(h)]
        f = norm([target[i] - eye[i] for i in range(3)])
        r = norm([f[1] * up[2] - f[2] * up[1], f[2] * up[0] - f[0] * up[2], f[0] * up[1] - f[1] * up[0]])
        u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]
        self.eye, self.basis = eye, (r, u, f)

    def project(self, p):
        d = [p[i] - self.eye[i] for i in range(3)]
        r, u, f = self.basis
        x, y, z = sum(d[i] * r[i] for i in range(3)), sum(d[i] * u[i] for i in range(3)), sum(d[i] * f[i] for i in range(3))
        if self.ortho:
            s = self.h / self.ortho
            return self.w / 2 + x * s, self.h / 2 - y * s, z, 1.0
        if z < 0.01:
            return None
        s = (self.h / 2) / math.tan(math.radians(self.fov / 2))
        return self.w / 2 + x * s / z, self.h / 2 - y * s / z, z, 1 / z

    def quads(self, quads, M, light=1.0, tint=None):
        for pos, uvs, tex, glow, ti in quads:
            P = [m4v(M, [p[0], p[1], p[2]]) for p in pos]
            n = norm(cross(sub(P[1], P[0]), sub(P[2], P[0])))
            if n == [0, 0, 0]:
                continue
            sh = min(1.0, 0.4 + 0.6 * (max(0, dot(n, norm(LIGHT0))) + max(0, dot(n, norm(LIGHT1)))))
            sh = sh * light if not glow else max(sh * light, 0.55 + 0.45 * sh)
            S = [self.project(p) for p in P]
            if any(s is None for s in S):
                continue
            # backface cull in screen space
            area = (S[1][0] - S[0][0]) * (S[2][1] - S[0][1]) - (S[2][0] - S[0][0]) * (S[1][1] - S[0][1])
            if area >= 0:
                continue
            tw, th = tex.size
            tp = tex.load()
            col = tint if (ti >= 0 and tint) else None
            for tri in ((0, 1, 2), (0, 2, 3)):
                self.tri([S[i] for i in tri], [uvs[i] for i in tri], tp, tw, th, sh, col)

    def tri(self, S, U, tp, tw, th, sh, tint):
        xs = [s[0] for s in S]
        ys = [s[1] for s in S]
        x0, x1 = max(0, int(min(xs))), min(self.w - 1, int(max(xs)) + 1)
        y0, y1 = max(0, int(min(ys))), min(self.h - 1, int(max(ys)) + 1)
        (ax, ay, az, aw), (bx, by, bz, bw), (cx, cy, cz, cw) = S
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9:
            return
        for y in range(y0, y1 + 1):
            py = y + .5
            for x in range(x0, x1 + 1):
                px = x + .5
                l0 = ((by - cy) * (px - cx) + (cx - bx) * (py - cy)) / den
                l1 = ((cy - ay) * (px - cx) + (ax - cx) * (py - cy)) / den
                l2 = 1 - l0 - l1
                if l0 < -1e-6 or l1 < -1e-6 or l2 < -1e-6:
                    continue
                w = l0 * aw + l1 * bw + l2 * cw
                z = (l0 * az + l1 * bz + l2 * cz) if self.ortho else (1 / w if w else 1e9)
                if z >= self.z[y][x]:
                    continue
                u = (l0 * U[0][0] * aw + l1 * U[1][0] * bw + l2 * U[2][0] * cw) / w
                v = (l0 * U[0][1] * aw + l1 * U[1][1] * bw + l2 * U[2][1] * cw) / w
                tx = min(tw - 1, max(0, int(u / 16 * tw)))
                ty = min(th - 1, max(0, int(v / 16 * th)))
                c = tp[tx, ty]
                if c[3] < 26:
                    continue
                if tint:
                    c = tuple(c[i] * tint[i] // 255 for i in range(3)) + (255,)
                self.z[y][x] = z
                self.px[x, y] = (int(c[0] * sh), int(c[1] * sh), int(c[2] * sh), 255)


def sub(a, b):
    return [a[i] - b[i] for i in range(3)]


def dot(a, b):
    return sum(a[i] * b[i] for i in range(3))


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def cube(frm, size, colour):
    """Player body part as quads on a flat colour."""
    tex = Image.new('RGBA', (1, 1), colour + (255,))
    el = {'from': list(frm), 'to': [frm[i] + size[i] for i in range(3)],
          'faces': {f: dict(uv=[0, 0, 16, 16], texture='#c') for f in FACE_VERTS}}
    return bake({'elements': [el]}, {'c': tex})


def part(pivot, rot):
    """ModelPart.translateAndRotate: translate by pivot/16 then rotationZYX(z, y, x)."""
    R = mm(mm(rz(math.degrees(rot[2])), ry(math.degrees(rot[1]))), rx(math.degrees(rot[0])))
    return chain(m4(None, [p / 16 for p in pivot]), m4(R))


POSES = {
    'item': dict(right=(-math.pi / 10, 0, 0), left=(-math.pi / 10 * 0, 0, 0)),
    'crossbow_hold': dict(right=(-math.pi / 2 + .1, -.3, 0), left=(-1.5, .6, 0)),
    'bow': dict(right=(-math.pi / 2, -.1, 0), left=(-math.pi / 2, .5, 0)),
}


def third_person(scene, item, display, pose='item', hand='right', skin=((198, 150, 120), (52, 40, 58), (34, 30, 44))):
    """Draw a player and the item in one hand. item: list of quads in model pixels."""
    ent = chain(m4(ry(180)), m4s((-1, -1, 1)), m4(None, (0, -1.501, 0)))
    face, coat, legs = skin
    arms = POSES[pose]
    ra, la = arms['right'], arms['left']
    if hand == 'left':
        ra, la = (arms['right'][0] * 0 - math.pi / 10 * 0, 0, 0), (arms['right'][0], -arms['right'][1], 0)
    body = [((0, 0, 0), (0, 0, 0), (-4, -8, -4), (8, 8, 8), face), ((0, 0, 0), (0, 0, 0), (-4, 0, -2), (8, 12, 4), coat),
            ((-5, 2, 0), ra, (-3, -2, -2), (4, 12, 4), coat), ((5, 2, 0), la, (-1, -2, -2), (4, 12, 4), coat),
            ((-1.9, 12, 0), (0, 0, 0), (-2, 0, -2), (4, 12, 4), legs), ((1.9, 12, 0), (0, 0, 0), (-2, 0, -2), (4, 12, 4), legs)]
    for pivot, rot, frm, size, col in body:
        scene.quads(cube(frm, size, col), chain(ent, part(pivot, rot), m4s(1 / 16)), light=.9)
        # hands a little lighter
        if size == (4, 12, 4) and pivot[1] == 2:
            scene.quads(cube((frm[0] - .01, 8, frm[2] - .01), (4.02, 2.02, 4.02), face), chain(ent, part(pivot, rot), m4s(1 / 16)), light=.9)
    pivot, rot = ((-5, 2, 0), ra) if hand == 'right' else ((5, 2, 0), la)
    sign = 1 if hand == 'right' else -1
    hold = chain(ent, part(pivot, rot), m4(rx(-90)), m4(ry(180)), m4(None, (sign / 16, 2 / 16, -10 / 16)))
    scene.quads(item, chain(hold, display_matrix(display, hand == 'left')))


def first_person(scene, item, display, hand='right', use=None, power=1.0):
    sign = 1 if hand == 'right' else -1
    M = chain(m4(None, (sign * .56, -.52, -.72)))
    if use == 'bow':
        M = chain(M, m4(None, (sign * -.2785682, .18344387, .15731531)), m4(rx(-13.935)), m4(ry(sign * 35.3)),
                  m4(rz(sign * -9.785)), m4(None, (0, 0, power * .04)), m4s((1, 1, 1 + power * .2)), m4(ry(-sign * 45)))
    elif use == 'crossbow':
        M = chain(M, m4(None, (sign * -.4785682, -.094387, .05731531)), m4(rx(-11.935)), m4(ry(sign * 65.3)),
                  m4(rz(sign * -9.785)), m4(None, (0, 0, power * .04)), m4s((1, 1, 1 + power * .2)), m4(ry(-sign * 45)))
    elif use == 'charged':
        M = chain(M, m4(None, (sign * -.641864, 0, 0)), m4(ry(sign * 10)))
    scene.quads(item, chain(M, display_matrix(display, hand == 'left')))


# =================================================================== painting
def legend(guard, grip, gem, tier, extra=None, glow=None, depth=None):
    """Character legend for hilts and fittings. Lowercase a-e: guard levels 1-5; p q o: pommel
    levels 2 4 5; h i j k: grip levels 1-4; w x: raised wrap levels 4 and 2; u v y z: jewel levels
    2-5; A-E: accent ramp levels 1-5; 0: near-black."""
    g = glow if glow is not None else (0, 5, 7, 11, 13)[tier]
    d = dict(guard=1.0, pommel=1.15, grip=.8, wrap=.9, gem=1.25, accent=1.05)
    d.update(depth or {})
    L = {}
    for i, k in enumerate('abcde'):
        L[k] = (tone(guard, i + 1), d['guard'], 'guard')
    for k, lv in zip('pqo', (2, 4, 5)):
        L[k] = (tone(guard, lv), d['pommel'], 'pommel')
    for i, k in enumerate('hijk'):
        L[k] = (tone(grip, i + 1), d['grip'], 'grip')
    L['w'] = (tone(grip, 4), d['wrap'], 'wrap')
    L['x'] = (tone(grip, 2), d['wrap'], 'wrap')
    for k, lv in zip('uvyz', (2, 3, 4, 5)):
        L[k] = (tone(gem, lv), d['gem'], 'gem', g if lv >= 3 else 0)
    if extra:
        for i, k in enumerate('ABCDE'):
            L[k] = (tone(extra, i + 1), d['accent'], 'accent')
    L['0'] = (tone('obsid', 0), d['guard'], 'guard')
    for k in '#sfrtSF':
        L[k] = ((255, 0, 255), .5, {'#': 'blade', 's': 'spine', 'f': 'fuller', 'r': 'rune', 't': 'tooth',
                                    'S': 'spine', 'F': 'fuller'}[k])
    return L


def shade_blade(c, steel, gem, tier, rune_glow=12, edge=(0.26, 0.38, 0.5), runes_from=3, rune_tone=None):
    """Colour and depth for blade pixels ('#' blade, 's' spine, 'f' fuller, 'r' rune, 't' tooth).

    Every pixel looks at the empty space around it: pixels on the rim are a ground edge, thin and
    bright where the rim faces the light (top left) and darker where it faces away; the next ring
    is the bevel; the rest is the thick core. A spine stays thick with a lit chamfer, a fuller is a
    recessed groove, runes glow from the Exalted tier on (runes_from) and are fuller before that."""
    kinds = ('blade', 'spine', 'fuller', 'rune', 'tooth')
    cells = {p for p, m in c.mat.items() if m in kinds}
    lx, ly = -0.6, -0.8

    def rim(x, y):
        n = [0, 0]
        hit = False
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                if (i or j) and not c.has(x + i, y + j):
                    n[0] += i
                    n[1] += j
                    hit = True
        return hit, n

    info = {}
    for (x, y) in cells:
        hit, n = rim(x, y)
        info[x, y] = (0 if hit else None, n)
    # second ring and core: inherit the normal of the nearest rim pixel
    for (x, y) in cells:
        if info[x, y][0] is None:
            best = None
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    q = info.get((x + i, y + j))
                    if q and q[0] == 0:
                        best = q[1] if best is None else [best[0] + q[1][0], best[1] + q[1][1]]
            info[x, y] = (1, best) if best else (2, [0, 0])
    out = {}
    for (x, y) in cells:
        m = c.mat[x, y]
        d, n = info[x, y]
        ln = math.hypot(*n) or 1
        facing = (n[0] * lx + n[1] * ly) / ln if d < 2 else 0
        if m == 'spine':
            lv = 4 if facing > .3 else 2 if facing < -.3 else 3
            out[x, y] = (lv, edge[2], 0)
            continue
        if m == 'rune' and tier >= runes_from:
            out[x, y] = ('rune', .37, rune_glow)
            continue
        if m == 'rune' and not any(c.mat.get((x, y + j)) == 'fuller' for j in (-1, 1)):
            m = 'blade'     # a rune slot outside a fuller is plain steel until it wakes
        if m in ('fuller', 'rune'):
            out[x, y] = (2, edge[1] - .02, 0)
            continue
        if d == 0:
            lv = 5 if facing > .25 else 4 if facing > -.25 else 3
            if m == 'tooth':
                lv = max(lv, 4)
            z = edge[0]
        elif d == 1:
            lv = 4 if facing > .25 else 3
            z = edge[1]
        else:
            lv, z = 3, edge[2]
        # chamfer beside a spine
        if any(c.mat.get((x + i, y)) == 'spine' for i in (-1, 1)) and d >= 1:
            lv, z = max(lv, 4), edge[2]
        out[x, y] = (lv, z, 0)
    for (x, y), (lv, z, g) in out.items():
        if lv == 'rune':
            c.put(x, y, tone(rune_tone or gem, 5 if tier >= 4 else 4), z, 'rune', g)
        else:
            c.put(x, y, tone(steel, lv), z, 'blade', g)


def grid_rows(s):
    return [r for r in s.strip('\n').split('\n')]


def overlay(base, *layers):
    """Stack equal-size grids: '.' and ' ' keep the cell below, ',' clears it, anything else paints."""
    rows = [list(r) for r in grid_rows(base)]
    for lay in layers:
        if not lay:
            continue
        for y, r in enumerate(grid_rows(lay)):
            for x, k in enumerate(r):
                if k == ',':
                    rows[y][x] = '.'
                elif k not in ' .':
                    rows[y][x] = k
    return '\n'.join(''.join(r) for r in rows)


# =================================================================== clan blades
def profile(rows, spine=None, fuller=None, runes=(), teeth=(), w=None):
    """Grid rows from per-row (left, right) columns. spine 'left'/'right' puts a thick back on
    that side; fuller is an offset from the spine (or the centre) for a groove; runes and teeth
    are row indices."""
    width = w or max(r for _, r in rows) + 2
    out = []
    for y, (l, r) in enumerate(rows):
        row = ['.'] * width
        for x in range(l, r + 1):
            row[x] = '#'
        if spine == 'left':
            row[l] = 's'
        elif spine == 'right':
            row[r] = 's'
        if fuller is not None and r - l >= 3:
            fx = (l + fuller) if spine == 'left' else (r - fuller) if spine == 'right' else (l + r) // 2
            if l < fx < r:
                row[fx] = 'r' if y in runes else 'f'
        if y in teeth:
            side, = [t for t in teeth[y]] if isinstance(teeth, dict) else ['l']
        out.append(''.join(row))
    return out


def curve(top, n, centre, half, spine=None, fuller=None, runes=(), width=12):
    """A curved blade: row y (0 = tip) centred on centre(t) with half width half(t), t = y/(n-1)."""
    rows = []
    for y in range(n):
        t = y / (n - 1)
        c, h = centre(t), half(t)
        l, r = int(math.floor(c - h + .5)), int(math.floor(c + h - .5 + .5))
        rows.append((l, max(l, r)))
    return profile(rows, spine, fuller, runes, w=width)


def hilt(*rows):
    return list(rows)


# Each set: a grid (tip at the top) and per-tier ornament overlays keyed by first row index.
# '#' blade, 's' spine, 'f' fuller, 'r' rune slot (glows from Exalted), 't' thorn or tooth.
BLADE_ART = {}

BLADE_ART['vesper'] = dict(   # Sanguine Edge: a swept-hilt rapier with a knuckle bow
    grid='''
.....#......
.....##.....
.....##.....
.....##.....
.....#r.....
.....##.....
.....##.....
.....##.....
.....#r.....
.....##.....
.....##.....
.....##.....
.....#r.....
.....##.....
.....##.....
.....##.....
.....##.....
....d##c....
...d.##.b...
..d..##..b..
.eddddccccb.
.b...ki...b.
.....wx...b.
.....ki...b.
.....wx..b..
.....ki.b...
....qoqb....
....pyzp....
.....bb.....''',
    tiers={2: {19: '.d........c.', 20: '.....vy.....'},
           3: {18: '.e........b.', 21: 'cb........b.'},
           4: {16: '..e......c..', 17: '.e.d....b.b.'}})

BLADE_ART['strigoi'] = dict(   # Gravehook: a blade that curls into a reaping hook
    grid='''
....sssss...
...s#####s..
..s##...##s.
..s#.....#s.
.s#......##s
.s#......##s
.#.......##s
.#.......##s
.........##s
........###s
........##s.
.......#r#s.
.......##s..
.......##s..
......###s..
......##s...
......##s...
.....d##cb..
...dcdccbba.
......kia...
......wx....
......ki....
......wx....
......ki....
......ki....
.....qoqb...
.....pyzb...
......bb....''',
    tiers={2: {18: '..e.....  b.', 17: '..   vy     '},
           3: {19: '..c.......a.', 3: ' ,          '},
           4: {16: '....e....c..', 19: '..d.....b.a.'}})

BLADE_ART['lilin'] = dict(   # Hexblood Athame: a waved ritual dagger under a crescent
    grid='''
.....#.....
.....##....
....###....
....#f##...
....#f##...
...##f#....
...##r#....
....#f##...
....#f##...
...##f#....
...##r#....
....#f##...
....###....
.e..###..c.
.d.d###c.b.
.cdddddccb.
..bccccbb..
....kji....
....xwx....
....kji....
....xwx....
....kji....
...dqoqb...
..d.pyz.b..
..b.....a..''',
    tiers={2: {12: 'e.........c', 16: '    vy     '},
           3: {13: 'e.........c', 14: 'd.........b'},
           4: {11: 'e..      .c', 12: 'd.e.   .c.b'}})

BLADE_ART['draugr'] = dict(   # Barrowbrand: a barrow greatsword with a runed fuller
    grid='''
......#......
.....###.....
.....###.....
....##f##....
....##f##....
....##r##....
....##f##....
....##f##....
....##f##....
....##r##....
....##f##....
....##f##....
....##f##....
....##r##....
....##f##....
....##f##....
....##f##....
....##r##....
....##f##....
....##f##....
....##f##....
....#####....
...c#####b...
edddddddddddc
b.bccccccba.a
.....kji.....
.....xwx.....
.....kji.....
.....xwx.....
.....kji.....
.....xwx.....
.....kji.....
....bcdcb....
....dqoqb....
....pyzvb....
....bqqpa....
.....bbb.....''',
    tiers={2: {23: '     vyz     ', 22: '..d      b...'},
           3: {22: 'e.d......b..c', 25: 'c...........a'},
           4: {21: 'e..c.....b..c', 22: 'dc.......  bb'}})

BLADE_ART['frost'] = dict(   # Rimebrand: a clipped falchion that widens toward the point
    grid='''
...s.......
...s#......
...s##.....
...s###....
...s####...
...sf###...
...sf####..
...sr####..
...sf####..
...sf###...
...sf###...
...sr###...
...sf##....
...sf##....
...sf##....
...s###....
...s###....
.ddddddcccb
.b..kji...b
....xwx....
....kji....
....xwx....
....kji....
...dqoqb...
...pyzvp...
....bbb....''',
    tiers={2: {16: '..d.   .b..', 17: '    vyz    '},
           3: {18: 'cb.     ..a', 16: '.d.     ..b'},
           4: {15: '.e.     .c.', 16: 'd.d     .bc'}})

BLADE_ART['moonhowl'] = dict(   # Crescent Fang: a waxing-moon knife on a short glaive hilt
    grid='''
.......#...
......##...
......##s..
.....###s..
.....##s...
....###s...
....#rs....
...###s....
...##fs....
...##fs....
...#rfs....
...###s....
....##fs...
....###s...
....###s...
.....##s...
..e.###.c..
..dddddccb.
.....kj....
.....xw....
.....kj....
.....xw....
.....kj....
....dqob...
....pyzp...
.....bb....''',
    tiers={2: {16: '.e.  vy  c.', 15: '.d.       .'},
           3: {17: 'ed       bb', 18: 'b........a.'},
           4: {14: '.e.......c.', 15: 'e.d.....b.c'}})

BLADE_ART['bloodmaw'] = dict(   # Gorecleaver: a butcher's cleaver with a hanging hole
    grid='''
..s######..
..s#######.
..s#.#####.
..s#######.
..sf######.
..sf######.
..sr######.
..sf#####..
..sf#####..
..sf#####..
..sr####...
..s#####...
..s####....
..s###.....
..s##......
.dddcb.....
.b.kjb.....
...xwx.....
...kji.....
...xwx.....
...kji.....
...xwx.....
..dqoqb....
..pyzvp....
...bbb.....''',
    tiers={2: {15: '.dd vy .....'[:11], 16: 'e          '},
           3: {14: '.c         ', 16: 'e.......  .'},
           4: {13: '.e         ', 15: 'e   ccb....'[:11]}})

BLADE_ART['thornhide'] = dict(   # Briarheart: living heartwood grown into a thorned blade
    grid='''
.....#.....
.....##....
....###....
...t###....
....###t...
....####...
...t###....
....####t..
....##r#...
..t####....
....####t..
....##r#...
..t####....
....####t..
....####...
..d.####.b.
.dcdcddcbcb
.b..kji..a.
....xwx....
....kji....
....xwx....
....kji....
...dqoqb...
...pyzvb...
....bbb....''',
    tiers={2: {14: '.d.     .c.', 16: '     vy    '},
           3: {15: 'e.d.    .bc', 17: 'b.........a'},
           4: {13: 'e.        c', 14: 'de.     .cb'}})

BLADE_ART['dawn'] = dict(   # Solstice: the order's straight longsword
    grid='''
......#......
.....###.....
.....#f#.....
.....#f#.....
.....#f#.....
.....#r#.....
.....#f#.....
.....#f#.....
.....#f#.....
.....#r#.....
.....#f#.....
.....#f#.....
.....#f#.....
.....#r#.....
.....#f#.....
.....#f#.....
.....#f#.....
.....#f#.....
.....###.....
....d###c....
eddddddcccccb
.b..bkjib..b.
.....kji.....
.....xwx.....
.....kji.....
.....xwx.....
.....kji.....
....dqoqb....
....pyzvp....
....bqqpb....
.....bbb.....''',
    tiers={2: {18: '....e   c....', 19: '...d.   .b...', 20: '     dvyc    '},
           3: {19: 'e..d.   .b..c', 21: 'c...........a'},
           4: {17: '..e.     .c..', 18: '.e.e     c.c.'}})

BLADE_ART['gunwarden'] = dict(   # Warden Sabre: a cavalry sabre under a brass D-guard
    grid='''
.........#..
........##..
........#s..
.......##s..
.......##s..
......##s...
......#rs...
......#fs...
.....##s....
.....#fs....
.....#rs....
.....#fs....
....##s.....
....#fs.....
....#rs.....
....#fs.....
....##s.....
....##s.....
....##s.....
...dddddcb..
..d..kj.....
..c..xw.....
..c..kj.....
..c..xw.....
..b..kj.....
...bqoqb....
....pyzp....
.....bb.....''',
    tiers={2: {18: '...d.....c..', 19: '....vy......'},
           3: {20: '.d......b...', 24: '.a..........'},
           4: {17: '..e......c..', 18: '.e.......c.c'}})

BLADE_ART['arcanum'] = dict(   # Glyphblade: a broad runed short sword
    grid='''
......#......
.....###.....
....##r##....
....##f##....
....#####....
...###r##....
...##f###....
...###r##....
....##f##....
....##r##....
....##f##....
....#####....
...c#####b...
.edddddddcbb.
.b..bkjib..a.
.....kji.....
.....xwx.....
.....kji.....
.....xwx.....
....dqoqb....
....pyzvp....
.....bbb.....''',
    runes_from=1,
    tiers={2: {12: '.d.c     b.c.', 13: '     vyz     '},
           3: {13: 'e            ', 14: 'cb.......  .a'},
           4: {11: '.e.       .c.', 12: 'e.d       .bc'}})

BLADE_ART['nightblade'] = dict(   # Nightkiss: a forward-bent kukri, wide at the belly
    grid='''
........#..
.......###.
......####.
.....s####.
....s####..
...s#f###..
...s#r##...
..s#f###...
..s#f##....
..s#r##....
..s#f#.....
..s##......
..s###.....
...s##.....
..dddccb...
.b.kji.a...
...xwx.....
...kji.....
...xwx.....
...kji.....
..dqoqb....
..pyzvp....
...bbb.....''',
    tiers={2: {13: '.d.....b...', 14: '....vy.....'},
           3: {14: 'e.......c..', 15: 'b.......a..'},
           4: {12: '.e.....c...', 13: 'e.d...b.c..'}})


# =================================================================== weapons
class Weapon:
    """One 3D held model (and its state variants) with how it is held."""

    def __init__(self, id, model, grip, kind, k=1.0, sockets=(), tweak=None, states=None, glint=None):
        self.id, self.model, self.grip, self.kind, self.k = id, model, grip, kind, k
        self.sockets = list(sockets)
        self.tweak = tweak or {}
        self.states = states or {}      # suffix -> Model sharing this weapon's atlas
        self.glint = glint


# Where the vanilla sprites are held (model pixels) and how the upright models turn onto them.
GRIP_SWORD = (2.94, 2.93, 8)
GRIP_BOW = (4.8, 10.8, 8)
GRIP_CROSSBOW = (5.0, 11.0, 8)


def place(canvas, grip_px, model, centre=(8, 8)):
    """Centre a canvas on the model (8, 8) so every weapon stays inside the element limits.
    Returns the model position of the canvas's top-left corner."""
    ox = round(centre[0] - canvas.w / 2)
    oy = round(centre[1] + canvas.h / 2)
    model.layer(canvas, ox, oy)
    return (ox, oy)


def to_model(origin, p, z=8.0):
    return (origin[0] + p[0], origin[1] - p[1], z)


def grip_of(canvas, mats=('grip', 'wrap')):
    cells = [p for p, m in canvas.mat.items() if m in mats]
    return (sum(x + .5 for x, _ in cells) / len(cells), sum(y + .5 for _, y in cells) / len(cells))


def guard_sockets(canvas, origin, n=3):
    rows = {}
    for (x, y), m in canvas.mat.items():
        if m == 'guard':
            rows.setdefault(y, []).append(x)
    y = max(rows, key=lambda r: (len(rows[r]), -r))
    xs = sorted(rows[y])
    gx = grip_of(canvas)[0]
    mid = min(xs, key=lambda x: abs(x + .5 - gx))
    pts = [(mid + .5, y + .5), (xs[0] + 1.5, y + .5), (xs[-1] - .5, y + .5)]
    return [to_model(origin, p) for p in pts[:n]]


def blade(s, tier):
    art = BLADE_ART[s]
    steel, guard, grip, stone = kit(s, tier)[1]
    rows = art['grid']
    for t in (2, 3, 4):
        if tier >= t and t in art['tiers']:
            g = grid_rows(rows)
            for r, line in art['tiers'][t].items():
                g[r] = overlay(g[r], line)
            rows = '\n'.join(g)
    g = grid_rows(rows)
    c = Canvas(max(len(r) for r in g), len(g))
    c.stamp(g, 0, 0, legend(guard, grip, stone, tier))
    shade_blade(c, steel, stone, tier, runes_from=art.get('runes_from', 3),
                rune_tone=None if tier >= 3 else stone)
    m = Model(64)
    gp = grip_of(c)
    o = place(c, gp, m)
    gm = to_model(o, gp)
    return m, gm, guard_sockets(c, o), c


def model_json(w, model, elements, suffix=''):
    tex = no('item/held/' + w.id)
    j = {'textures': {'t': tex, 'particle': tex}, 'gui_light': 'front', 'elements': elements}
    j['display'] = display_for(w)
    return j


def display_for(w):
    if w.kind == 'sword':
        return compose(HANDHELD, GRIP_SWORD, rz(-45), w.grip, w.k, w.tweak)
    if w.kind == 'bow':
        return compose(BOW, GRIP_BOW, rz(-45), w.grip, w.k, w.tweak)
    if w.kind == 'crossbow':
        return compose(CROSSBOW, GRIP_CROSSBOW, rz(45), w.grip, w.k, w.tweak)
    if w.kind == 'gun':
        return compose(HANDHELD, GRIP_SWORD, IDENT, w.grip, w.k, w.tweak)
    raise ValueError(w.kind)


# =================================================================== drawing in characters
class Sketch:
    """A character grid drawn with shapes, stamped onto a Canvas through a legend afterwards."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.g = {}

    def set(self, x, y, k):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            if k in (None, ','):
                self.g.pop((x, y), None)
            else:
                self.g[x, y] = k

    def get(self, x, y):
        return self.g.get((int(x), int(y)))

    def rect(self, x0, y0, x1, y1, k):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.set(x, y, k)

    def text(self, rows, x0, y0):
        for j, r in enumerate(grid_rows(rows) if isinstance(rows, str) else rows):
            for i, k in enumerate(r):
                if k == ',':
                    self.set(x0 + i, y0 + j, None)
                elif k not in '. ':
                    self.set(x0 + i, y0 + j, k)

    def line(self, x0, y0, x1, y1, k, w=1):
        n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
        for i in range(n + 1):
            t = i / n
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            for a in range(w):
                for b in range(w):
                    self.set(math.floor(x + a - (w - 1) / 2), math.floor(y + b - (w - 1) / 2), k)

    def disc(self, cx, cy, r, k):
        for y in range(int(cy - r - 1), int(cy + r + 2)):
            for x in range(int(cx - r - 1), int(cx + r + 2)):
                if (x + .5 - cx) ** 2 + (y + .5 - cy) ** 2 <= r * r:
                    self.set(x, y, k)

    def sweep(self, path, half, k='#', spine=None, fuller=None, frange=(0.1, 0.85), runes=(), sk='s'):
        """Rasterise a band along a polyline (base first). half(t) -> (left, right) widths across
        the travel direction, t from 0 at the base to 1 at the tip. spine 'left'/'right' marks the
        outer pixel row on that side as sk; fuller is a groove offset from the centre line."""
        segs, total = [], 0
        for a, b in zip(path, path[1:]):
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            segs.append((a, b, total, L))
            total += L
        pad = 4
        xs = [p[0] for p in path]
        ys = [p[1] for p in path]
        inside = {}
        for y in range(int(min(ys)) - pad - 4, int(max(ys)) + pad + 5):
            for x in range(int(min(xs)) - pad - 4, int(max(xs)) + pad + 5):
                px, py = x + .5, y + .5
                best = None
                for a, b, s0, L in segs:
                    dx, dy = b[0] - a[0], b[1] - a[1]
                    u = max(0, min(1, ((px - a[0]) * dx + (py - a[1]) * dy) / (L * L or 1)))
                    qx, qy = a[0] + dx * u, a[1] + dy * u
                    d = math.hypot(px - qx, py - qy)
                    if best is None or d < best[0] - 1e-9:
                        side = (dx * (py - qy) - dy * (px - qx)) / (L or 1)
                        best = (d, (s0 + u * L) / total, side, (dx / (L or 1), dy / (L or 1)))
                d, t, side, dirn = best
                lw, rw = half(t)
                if -lw <= side <= rw and d <= max(lw, rw) + .01:
                    inside[x, y] = (t, side, dirn)
        for (x, y), (t, side, dirn) in inside.items():
            ch = k
            if fuller is not None and frange[0] <= t <= frange[1] and abs(side - fuller) < .5:
                ch = 'r' if any(abs(t - r) * total < .6 for r in runes) else 'f'
            self.set(x, y, ch)
        if spine:
            for (x, y), (t, side, dirn) in inside.items():
                nx, ny = (-dirn[1], dirn[0]) if spine == 'right' else (dirn[1], -dirn[0])
                ox, oy = round(nx), round(ny)
                if (x + ox, y + oy) not in inside and (x + round(nx * .7), y + round(ny * .7)) not in inside:
                    self.set(x, y, sk)
        return inside

    def rows(self):
        return [''.join(self.g.get((x, y), '.') for x in range(self.w)) for y in range(self.h)]


def arc(cx, cy, r, a0, a1, n=24):
    """Points on a circle (degrees, 0 = right, 90 = up in canvas terms)."""
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy - r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


# =================================================================== builders
def canvas_from(sk, L, steel=None, gem=None, tier=1, **shade):
    """Stamp a Sketch through legend L; shade its blade chars with the steel ramp."""
    c = Canvas(sk.w, sk.h)
    c.stamp(sk.rows(), 0, 0, L)
    if steel:
        shade_blade(c, steel, gem or steel, tier, **shade)
    return c


def mat(ramp_name, level, depth, kind='solid', glow=0):
    return (tone(ramp_name, level), depth, kind, glow)


def shaft(sk, x, y0, y1, w=2, k=('S', 'T'), wraps=(), wk=('W', 'X')):
    """A pole: lit left column, shaded right column, optional wrapped bands (row ranges)."""
    for y in range(y0, y1 + 1):
        band = any(a <= y <= b for a, b in wraps)
        for i in range(w):
            ch = (wk if band else k)[0 if i == 0 else 1]
            if band and (y % 2):
                ch = (wk[1], wk[0])[0 if i == 0 else 1] if w > 1 else wk[1]
            sk.set(x + i, y, ch)


def pole_legend(wood, fit, wrap, gem, glow=8, extra=None, depth=None):
    """Legend for polearms: S/T shaft (lit, shaded), W/X wraps, a-e fittings, u-z gem, p q o pommel."""
    d = dict(shaft=.8, wrap=.9, guard=1.0, pommel=1.1, gem=1.2)
    d.update(depth or {})
    L = legend(fit, wrap, gem, 2, extra=extra, glow=glow, depth=dict(guard=d['guard'], pommel=d['pommel'], gem=d['gem']))
    L['S'] = mat(wood, 4, d['shaft'], 'grip')
    L['T'] = mat(wood, 2, d['shaft'], 'grip')
    L['U'] = mat(wood, 3, d['shaft'], 'grip')
    L['W'] = mat(wrap, 4, d['wrap'], 'wrap')
    L['X'] = mat(wrap, 2, d['wrap'], 'wrap')
    return L


SCYTHES = {
    # id: blade steel, edge glow ramp, shaft wood, fittings, wraps, gem, tier, options
    'reaper_scythe': dict(steel='iron', wood='wood', fit='blackiron', wrap='leather', gem='ash', tier=1, nib=True),
    'sanguine_scythe': dict(steel='bloodsteel', wood='oxblood', fit='pewter', wrap='sable', gem='garnet', tier=2,
                            nib=True),
    'gehenite_reaper': dict(steel='violet', glow='ichor', wood='obsid', fit='ichor', wrap='ink', gem='ichor', tier=3,
                            spikes=True),
    'last_night': dict(steel='snow', glow='veil', wood='ash', fit='silver', wrap='nightblue', gem='veil', tier=4,
                       moon=True, spikes=True),
    'crimson_scythe': dict(steel='crimson', wood='wood', fit='gold', wrap='sable', gem='rose', tier=3, big=True,
                           runes=True),
}


def scythe(id):
    o = SCYTHES[id]
    W, H = 30, 48
    sk = Sketch(W, H)
    sx = 22                           # shaft columns sx, sx+1
    top = 5
    big = o.get('big')
    # the blade: a long crescent leaving the head to the left, curling down to the point
    r = 17 if big else 15
    path = arc(sx - 1 + 2, top + r - 1, r, 88, 178 if big else 172, 28)
    half = (lambda t: (0.5 + 4.4 * (1 - t) ** 1.05, 0.9)) if big else (lambda t: (0.45 + 3.5 * (1 - t) ** 1.1, 0.8))
    sk.sweep(path, half, spine='left', fuller=-1.6 if big else -1.3, frange=(0.06, 0.62),
             runes=(0.2, 0.38, 0.56) if o.get('runes') else ())
    if o.get('glow'):
        sk.sweep(path, lambda t: (-0.1, 0.9) if t < .97 else (0, 0), k='g')
    # head: socket collar and a cap above the shaft
    shaft(sk, sx, top - 1, H - 3, wraps=[(31, 37)] if True else [])
    sk.text('''
.bc.
dcbb
dcba
.ca.''', sx - 1, top - 2)
    if o.get('spikes'):
        sk.text('''
..e
.d.''', sx + 1, top - 5)
    if o.get('moon'):
        sk.text('''
.yz.
y..z
.vy.''', sx - 1, top + 3)
        sk.text('''
dcb
.c.''', sx - 0, top + 6)
    else:
        sk.text('''
.yz.''', sx - 1, top + 1)
    if o.get('nib'):         # the snath's second handle
        sk.text('''
WXXc
XWWb''', sx - 4, 21)
    # butt: ferrule and pommel
    sk.text('''
.dc.
dqob
.bb.''', sx - 1, H - 4)
    L = pole_legend(o['wood'], o['fit'], o['wrap'], o['gem'], glow=(4, 6, 8, 11, 13)[o['tier']])
    L['g'] = (tone(o.get('glow') or o['steel'], 4), .27, 'edge', 12 if o.get('glow') else 0)
    c = canvas_from(sk, L, steel=o['steel'], gem=o['gem'], tier=o['tier'], runes_from=0)
    m = Model(64)
    gp = (sx + 1.0, 34.5)
    org = place(c, gp, m)
    socks = [to_model(org, p) for p in ((sx + 1.0, top), (sx + 1.0, H - 3), (sx + 1.0, 21.5))]
    return Weapon(id, m, to_model(org, gp), 'sword', sockets=socks, tweak=scythe_hold(tp_scale=.8, fp_scale=.66, tp_x=(0, .57, -.82)))  # blade hooks forward, away from the holder



# =================================================================== holds
def transpose(a):
    return [[a[j][i] for j in range(3)] for i in range(3)]


def frame(y_dir, x_hint):
    """Rotation whose columns are the world directions of model +x, +y, +z."""
    y = norm(y_dir)
    x = [x_hint[i] - dot(x_hint, y) * y[i] for i in range(3)]
    x = norm(x)
    z = cross(x, y)
    return [[x[i], y[i], z[i]] for i in range(3)]


def arm_frame(pose='item'):
    """Rotation of the third-person item frame (player facing +z) before the display transform."""
    ent = mm(ry(180), [[-1, 0, 0], [0, -1, 0], [0, 0, 1]])
    rot = POSES[pose]['right']
    arm = mm(mm(rz(math.degrees(rot[2])), ry(math.degrees(rot[1]))), rx(math.degrees(rot[0])))
    return mm(mm(mm(ent, arm), rx(-90)), ry(180))


def aim(ref, q, ctx, y_dir, x_hint, scale=1.0, shift=(0, 0, 0), pose='item'):
    """Tweak (for compose) that turns model +y toward y_dir and +x toward x_hint, in world space
    for third person (player facing +z, standing) or view space for first person."""
    rot = ref[ctx][0]
    R = euler(rot)
    A = arm_frame(pose) if ctx.startswith('third') else [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    D = frame(y_dir, x_hint)
    W = mm(mm(transpose(A), D), transpose(mm(R, q)))
    return (uneuler(W), list(shift), scale)


def long_hold(tp_scale=1.0, fp_scale=0.72, fp_shift=(0, 0, 0), tp_x=(0, -.57, .82)):
    """Polearms: shaft raised forward at about 55 degrees in third person, the head leaning toward
    the crosshair in first person."""
    q = rz(-45)
    return {
        'thirdperson_righthand': aim(HANDHELD, q, 'thirdperson_righthand', (0, .82, .57), tp_x, tp_scale),
        'firstperson_righthand': aim(HANDHELD, q, 'firstperson_righthand', (-.42, 1, -.32), (1, .3, 0), fp_scale, fp_shift),
    }


def scythe_hold(tp_scale=.8, fp_scale=.66, tp_x=(0, .57, -.82)):
    """The five scythes. Third person is long_hold's (blade forward). First person (round six): the head comes toward the camera and
    the snath lies flatter, so the crescent is seen almost side on and large (long_hold's upright head read as a small pickaxe head
    next to the vanilla swing, which carries a long item away from the camera and down; the flatter snath stays in view longer)."""
    q = rz(-45)
    return {
        'thirdperson_righthand': aim(HANDHELD, q, 'thirdperson_righthand', (0, .82, .57), tp_x, tp_scale),
        'firstperson_righthand': aim(HANDHELD, q, 'firstperson_righthand', (-.6, 1, -.02), (1, .25, 0), fp_scale),
    }


# =================================================================== material shading
STYLES = {
    #          lit rim, core, shaded rim, second lit row
    'metal': (5, 3, 1, 4),
    'polish': (5, 4, 2, 5),
    'wood': (4, 3, 1, 3),
    'dark': (3, 2, 0, 2),
    'cloth': (4, 2, 1, 3),
    'gem': (5, 4, 2, 5),
    'bone': (5, 4, 2, 4),
}


def autoshade(c, region, ramp_name, style='metal', grain=False, glow=0, lit=(-0.6, -0.8)):
    """Shade every pixel of one material region from its outline: rims that face the light
    (top left) are bright, rims that face away dark, a second lit row catches a soft highlight
    (a tube's specular stripe), wood gets broken grain streaks along its length."""
    hi, mid, lo, hi2 = STYLES[style]
    cells = [p for p, m in c.mat.items() if m == region]
    cs = set(cells)

    def normal(x, y):
        n = [0, 0]
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                if (i or j) and (x + i, y + j) not in cs:
                    n[0] += i
                    n[1] += j
        return n

    for (x, y) in cells:
        n = normal(x, y)
        if n != [0, 0]:
            f = (n[0] * lit[0] + n[1] * lit[1]) / (math.hypot(*n) or 1)
            lv = hi if f > .3 else lo if f < -.3 else mid
        else:
            up = (x, y - 1) in cs and normal(x, y - 1) != [0, 0]
            f = 0
            if up:
                nn = normal(x, y - 1)
                f = (nn[0] * lit[0] + nn[1] * lit[1]) / (math.hypot(*nn) or 1)
            lv = hi2 if f > .3 else mid
            if grain and ((x * 7 + (y // 3) * 5 + (y // 7)) % 9 == 0):
                lv = max(0, lv - 1)
        c.col[x, y] = tone(ramp_name, lv)
        if glow:
            c.glow[x, y] = glow


def auto(depth, region):
    """Legend entry for an auto-shaded region (colour comes later from autoshade)."""
    return ((255, 0, 255), depth, region, 0)


# =================================================================== firearms
IDENT = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]


def gun_hold(fp_scale=1.0, tp_scale=1.0, fp_shift=(0, 0, 0)):
    """Barrel (+x) forward, up (+y) up: aimed down the arms in third person (the guns use the
    crossbow-hold arm pose), pointing into the screen with a slight inward yaw in first person."""
    return {
        'thirdperson_righthand': aim(HANDHELD, IDENT, 'thirdperson_righthand', (0, 1, -.08), (0, .08, 1), tp_scale,
                                     pose='crossbow_hold'),
        'firstperson_righthand': aim(HANDHELD, IDENT, 'firstperson_righthand', (0, 1, .05), (-.1, .03, -1), fp_scale,
                                     [fp_shift[i] + (-2.5, 3.0, 0)[i] for i in range(3)]),
    }


def gun_legend(metal='iron', wood='wood', fit='brass', gem='opal', grip=None, glow=10, extra=None, depth=None):
    d = dict(metal=1.0, wood=1.0, grip=.9, fit=1.1, dark=.55, gem=1.2, accent=1.05)
    d.update(depth or {})
    L = legend(fit, grip or wood, gem, 2, extra=extra, glow=glow)
    L['M'] = auto(d['metal'], 'metal')
    L['N'] = auto(d['metal'] * .75, 'metal2')          # a slimmer tube (ramrod, rib)
    L['W'] = auto(d['wood'], 'wood')
    L['G'] = auto(d['grip'], 'gripwood')
    L['B'] = auto(d['fit'], 'brass')
    L['K'] = auto(d['dark'], 'lock')
    L['P'] = auto(d['fit'] + .1, 'plate')
    L['t'] = (tone('blackiron', 2), .25, 'trigger')
    L['l'] = (tone(fit, 3), .3, 'guardloop')
    L['n'] = (tone('obsid', 0), .5, 'bore')
    if extra:
        L['X'] = auto(d['accent'], 'accent')
    return L


def shade_gun(c, metal, wood, fit, extra=None, grip=None):
    autoshade(c, 'metal', metal, 'metal')
    autoshade(c, 'metal2', metal, 'metal')
    autoshade(c, 'wood', wood, 'wood', grain=True)
    autoshade(c, 'gripwood', grip or wood, 'wood', grain=True)
    autoshade(c, 'brass', fit, 'polish')
    autoshade(c, 'plate', fit, 'metal')
    autoshade(c, 'lock', 'blackiron', 'metal')
    if extra:
        autoshade(c, 'accent', extra, 'metal')


def bore(m, org, x, y0, y1, zs=(8.0,), size=None, colour=(14, 10, 16)):
    """Dark muzzle holes on the end face of a barrel (canvas column x is the last barrel column)."""
    top, bot = org[1] - y0, org[1] - (y1 + 1)
    h = top - bot
    s = size or min(1.0, h - .6)
    yc = (top + bot) / 2
    xe = org[0] + x + 1
    for z in zs:
        m.box([xe - .02, yc - s / 2, z - s / 2], [xe + .03, yc + s / 2, z + s / 2], {'east': colour})


def finish_gun(id, sk, L, colours, grip_px, sockets_px, bores=(), k=1.0, anim=None, extra_layers=(), hold=None):
    c = Canvas(sk.w, sk.h)
    c.stamp(sk.rows(), 0, 0, L)
    shade_gun(c, *colours)
    m = Model(64)
    org = place(c, grip_px, m)
    for b in bores:
        bore(m, org, *b)
    for fn in extra_layers:
        fn(m, org, c)
    if anim:
        m.anim = (c, anim)
    socks = [to_model(org, p) for p in sockets_px]
    return Weapon(id, m, to_model(org, grip_px), 'gun', k=k, sockets=socks, tweak=hold or gun_hold())


def flint_body(sk, length=19, barrel=('M', 2), lock=True, grip_k='G', stock='W', cap='B', y=3):
    """A flintlock pistol side view: barrel along the top, full stock under it, a down-swept grip."""
    bx0 = 6
    sk.rect(bx0, y, length, y + barrel[1] - 1, barrel[0])
    sk.rect(bx0 - 1, y + barrel[1], length - 3, y + barrel[1], stock)          # fore-stock
    sk.rect(3, y, bx0, y + barrel[1] + 1, stock)                              # breech wrist
    b = barrel[1]
    sk.sweep([(5.2, y + b + .3), (3.9, y + b + 3.6), (2.3, y + b + 7.2)], lambda t: (1.7 + .2 * t, 1.5 + .2 * t), k=grip_k)
    sk.disc(2.0, y + b + 8.0, 1.75, cap)
    if lock:
        sk.rect(5, y + 1, 8, y + barrel[1], 'P')                              # lock plate
        sk.text('''
KK.
.KK
..K''', 4, y - 2)                                                            # cock
        sk.set(8, y - 1, 'K')                                                 # frizzen
    sk.set(7, y + barrel[1] + 1, 't')
    sk.set(7, y + barrel[1] + 2, 't')
    sk.text('''
l..l
.ll.''', 6, y + barrel[1] + 2)
    sk.rect(length - 1, y, length, y + barrel[1] - 1, 'B')                    # muzzle band
    return (3.2, y + barrel[1] + 4.5)


def flintlock_pistol():
    sk = Sketch(21, 15)
    gp = flint_body(sk, 19)
    sk.rect(9, 6, 16, 6, 'N')                                                 # ramrod
    sk.rect(11, 3, 11, 4, 'B')                                                # barrel band
    L = gun_legend('iron', 'wood', 'brass', 'opal')
    return finish_gun('flintlock_pistol', sk, L, ('iron', 'wood', 'brass'), gp, [(6.5, 4.5)],
                      bores=[(19, 3, 4)])


def silver_flintlock():
    sk = Sketch(23, 15)
    gp = flint_body(sk, 21)
    sk.rect(9, 6, 18, 6, 'N')
    for x in (11, 15):
        sk.rect(x, 3, x, 4, 'B')
    sk.text('''
yz''', 6, 5)                                                                  # cabochon on the lock
    sk.set(1, 13, 'v')
    L = gun_legend('silver', 'leather', 'brass', 'opal', glow=9)
    return finish_gun('silver_flintlock', sk, L, ('silver', 'leather', 'brass'), gp,
                      [(6.5, 5.5), (11.5, 3.5), (15.5, 3.5)], bores=[(21, 3, 4)])


def ember_pistol():
    sk = Sketch(21, 15)
    gp = flint_body(sk, 19)
    for x in range(9, 18, 2):                                                 # cooling vents
        sk.set(x, 3, 'g')
    sk.rect(9, 6, 16, 6, 'N')
    sk.text('''
yz''', 6, 5)
    L = gun_legend('copper', 'bark', 'rust', 'opal', glow=10)
    L['g'] = (tone('opal', 4), 1.02, 'ember', 13)
    w = finish_gun('ember_pistol', sk, L, ('copper', 'bark', 'rust'), gp, [(6.5, 5.5), (12.5, 3.5)],
                   bores=[(19, 3, 4)], anim=ember_frames('opal'))
    return w


def ember_frames(gem, n=8):
    def fn(c, i):
        out = {}
        for (x, y), m in c.mat.items():
            if m == 'ember':
                ph = (i + x * 3 + y * 5) % n
                lv = [3, 4, 5, 4, 3, 2, 3, 4][ph]
                out[x, y] = tone(gem, lv)
        return out
    return dict(frames=n, frametime=3, fn=fn)


def pepperbox_revolver():
    sk = Sketch(20, 15)
    # six barrels in a cluster: three visible rows with grooves between
    for y, k in zip(range(2, 7), 'MnMnM'):
        sk.rect(7, y, 17, y, k if k == 'M' else 'K')
    sk.rect(17, 2, 18, 6, 'B')                                                # muzzle ring
    sk.rect(5, 2, 7, 6, 'P')                                                  # frame
    sk.rect(3, 4, 5, 7, 'P')
    sk.text('''
.KK
KK.
K..''', 2, 1)                                                                # bar hammer
    sk.sweep([(4.5, 7.5), (1.5, 13)], lambda t: (1.6, 1.5), k='G')
    sk.disc(1.2, 13.6, 1.5, 'B')
    sk.set(6, 8, 't')
    sk.set(6, 9, 't')
    sk.text('''
l..l
.ll.''', 5, 9)
    sk.text('yz', 5, 4)
    L = gun_legend('pewter', 'ivory', 'brass', 'opal', grip='ivory', depth=dict(metal=1.5, fit=1.6))
    L['K'] = (tone('blackiron', 1), 1.3, 'groove')
    w = finish_gun('pepperbox_revolver', sk, L, ('pewter', 'wood', 'brass', None, 'ivory'), (3.0, 10.0),
                   [(5.5, 4.5), (12.5, 2.5)], k=1.0)
    # six bores on the muzzle face: 3 rows x 2 columns
    org = w.model.layers[0][1], w.model.layers[0][2]
    for yy in (2, 4, 6):
        bore(w.model, org, 18, yy, yy, zs=(7.25, 8.75), size=.7)
    return w


def eclipse_handcannon():
    sk = Sketch(24, 17)
    sk.rect(6, 3, 20, 6, 'M')                                                 # the cannon
    for x in (8, 16):
        sk.rect(x, 2, x, 7, 'B')                                              # gold hoops
    sk.rect(20, 2, 21, 7, 'B')                                                # flared mouth
    sk.rect(22, 1, 22, 8, 'B')
    sk.rect(3, 3, 6, 7, 'P')                                                  # breech
    sk.rect(2, 4, 2, 5, 'B')                                                  # cascabel
    sk.text(['.yz.', 'yZZz', '.vy.'], 10, 3)                                  # the void eye
    sk.text(['KK.', '.KK'], 3, 1)
    sk.sweep([(5.0, 7.3), (3.8, 10.5), (2.3, 13.8)], lambda t: (1.9, 1.7), k='G')
    sk.disc(2.1, 14.4, 1.8, 'B')
    sk.set(7, 8, 't')
    sk.set(7, 9, 't')
    sk.text(['l..l', '.ll.'], 6, 9)
    L = gun_legend('obsid', 'ink', 'gold', 'ichor', grip='sable', glow=12,
                   depth=dict(metal=1.6, fit=1.8, gem=1.75, wood=1.2))
    L['Z'] = (tone('ichor', 5), 1.85, 'gem', 15)
    w = finish_gun('eclipse_handcannon', sk, L, ('obsid', 'ink', 'gold', None, 'sable'), (3.6, 11.0),
                   [(11.5, 2.5), (14.5, 4.5), (4.5, 5.5)], bores=[(22, 3, 6)], k=.95,
                   anim=pulse_frames('ichor'))
    return w


def pulse_frames(gem, n=10):
    def fn(c, i):
        out = {}
        a = .5 + .5 * math.sin(i / n * math.pi * 2)
        for (x, y), m in c.mat.items():
            if m == 'gem':
                base = c.col[x, y]
                hi = tone(gem, 5)
                out[x, y] = blend(base, hi, a * .55)
        return out
    return dict(frames=n, frametime=2, fn=fn)


def long_gun(sk, length, y=4, barrels=2, butt=True):
    """Shotgun side view: barrels on top, a fore-end under them, receiver, wrist and a butt."""
    sk.rect(9, y, length, y + barrels - 1, 'M')
    sk.rect(10, y + barrels, length - 7, y + barrels + 1, 'W')               # fore-end
    sk.rect(6, y - 1, 10, y + barrels + 1, 'P')                              # receiver
    sk.sweep([(7, y + barrels + .5), (2.5, y + barrels + 4.5)], lambda t: (1.6, 1.6), k='G')
    if butt:
        sk.text('''
.WWW
WWWW
WWWW
WWW.''', 0, y + barrels + 3)
        sk.rect(0, y + barrels + 3, 0, y + barrels + 6, 'B')
    sk.set(8, y + barrels + 2, 't')
    sk.text('''
l..l
.ll.''', 7, y + barrels + 2)


def double_barrel():
    sk = Sketch(30, 14)
    long_gun(sk, 28, 4, 2)
    sk.rect(9, 3, 28, 3, 'N')                                                # top rib
    sk.text('''
KK
.KK''', 5, 1)                                                                # twin hammers
    sk.text('yz', 7, 5)
    L = gun_legend('steel', 'wood', 'brass', 'opal', depth=dict(metal=2.0, fit=2.1, wood=1.5, grip=1.0))
    L['N'] = (tone('blackiron', 3), .4, 'rib')
    w = finish_gun('double_barrel', sk, L, ('steel', 'wood', 'brass'), (6.0, 8.5), [(7.5, 5.5), (12.5, 7.5)],
                   bores=[(28, 4, 5, (7.0, 9.0), .9)], k=.9)
    return w


def dragonmouth():
    sk = Sketch(32, 15)
    long_gun(sk, 25, 5, 2)
    # the dragon's head: brow, upper jaw with teeth, lower jaw, glowing throat
    sk.text('''
..BBB.....
.BBByBB...
BBBBBBBBB.
MMgggggBBB
MMgggg.t.t
MMgggg....
BBBBBBB...
.BBBBB.t..''', 22, 2)
    sk.text('yz', 8, 6)
    L = gun_legend('blackiron', 'bark', 'brass', 'opal', depth=dict(metal=1.25, fit=1.6, wood=1.3, grip=1.0))
    L['g'] = (tone('opal', 4), 1.0, 'ember', 13)
    L['t'] = (tone('bone', 4), .6, 'tooth')
    w = finish_gun('dragonmouth', sk, L, ('blackiron', 'bark', 'brass'), (6.0, 9.5), [(23.5, 3.5), (8.5, 6.5)],
                   k=.9, anim=ember_frames('opal'))
    return w


def blunderbuss():
    sk = Sketch(30, 15)
    long_gun(sk, 22, 5, 2)
    sk.text('''
....BB
..BBBB
BBBBBB
BBBBBB
..BBBB
....BB''', 22, 3)                                                            # the brass bell
    sk.text('''
KK.
.KK
..K''', 5, 2)
    L = gun_legend('iron', 'wood', 'brass', 'opal', depth=dict(metal=1.1, fit=1.25, wood=1.3, grip=1.0))
    w = finish_gun('blunderbuss', sk, L, ('iron', 'wood', 'brass'), (6.0, 9.5), [], k=.9)
    m = w.model
    org = m.layers[0][1], m.layers[0][2]
    # a dark flared mouth on the end of the bell
    xe = org[0] + 28
    yc = org[1] - 6.0
    m.box([xe - .02, yc - 1.6, 8 - 1.6], [xe + .03, yc + 1.6, 8 + 1.6], {'east': (24, 18, 14)})
    return w


def repeating_crossbow():
    sk = Sketch(30, 16)
    long_gun(sk, 26, 7, 1)
    sk.disc(12.5, 4.5, 3.6, 'W')                                              # the bolt drum
    sk.disc(12.5, 4.5, 1.3, 'B')
    sk.rect(18, 6, 26, 6, 'N')                                                # bolt groove rail
    sk.text('''
KK....
.KKKKK''', 4, 1)                                                             # cocking lever
    L = gun_legend('iron', 'wood', 'brass', 'opal', depth=dict(metal=.9, fit=1.4, wood=1.2))
    L['N'] = (tone('iron', 4), .5, 'rail')

    def prod(m, org, c):
        # the bow across the front, seen from above, with its string drawn back to the nut
        pk = Sketch(7, 23)
        pk.sweep(arc(-8, 11.5, 13.5, -52, 52, 16), lambda t: (.7, .7), k='W')
        pk.line(.5, 1.5, .5, 21.5, 's')
        LP = gun_legend('iron', 'bark', 'brass')
        LP['s'] = (tone('bone', 4), .15, 'string')
        p = Canvas(7, 23)
        p.stamp(pk.rows(), 0, 0, LP)
        autoshade(p, 'wood', 'bark', 'wood')
        m.layer(p, org[0] + 21, 8 - 11.5, org[1] - 7.5, plane='xz')
    w = finish_gun('repeating_crossbow', sk, L, ('iron', 'wood', 'brass'), (6.0, 10.5), [(12.5, 4.5), (8.5, 7.5)],
                   k=.9, extra_layers=[prod])
    return w


def union(models):
    u = Model(models[0].size)
    for m in models:
        u.layers += m.layers
        u.boxes += m.boxes
        u.images.update(m.images)
    return u


def build(w):
    """Elements of the base model and every state, on one shared atlas."""
    models = [w.model] + list(w.states.values())
    packed = pack(union(models))
    out = {'': elements(w.model, packed)[0]}
    for k, m in w.states.items():
        out[k] = elements(m, packed)[0]
    return out, packed


# =================================================================== bows
BOWS = {
    # id: limb ramp, grip wrap, string, height, bend, recurve, extras
    'yew_longbow': dict(wood='wood', wrap='leather', string='bone', fit='brass', gem='opal', h=33, curve=3.2,
                        recurve=0, nock='bone'),
    'bone_recurve': dict(wood='bone', wrap='sable', string='parch', fit='blackiron', gem='garnet', h=27, curve=2.6,
                         recurve=2.2, nock='blackiron', bands=True),
    'gehenite_warbow': dict(wood='obsid', wrap='ink', string='ichor', fit='ichor', gem='ichor', h=31, curve=3.0,
                            recurve=1.2, nock='ichor', spikes=True, glow_string=True),
    'starfall_bow': dict(wood='snow', wrap='nightblue', string='glass', fit='silver', gem='veil', h=29, curve=2.8,
                         recurve=1.6, nock='veil', stars=True, glow_string=True),
}


def bow_canvas(o, pull):
    """pull: None at rest, 0..2 while drawing. The bow stands upright, the arrow points to -x,
    limbs bend back toward the string (+x); drawing pulls the string's middle back and flexes
    the limbs further. Returns the canvas, the grip and the nock point."""
    H = o['h']
    W = 26
    cx, cy = 7, H // 2
    flex = [0, .8, 1.6, 2.4][0 if pull is None else pull + 1]
    draw = [0, 3.5, 6, 8.5][0 if pull is None else pull + 1]
    sk = Sketch(W, H)
    tips = []
    for sgn in (-1, 1):
        pts = []
        n = 16
        for i in range(n + 1):
            t = i / n
            y = cy + sgn * (2 + (H / 2 - 3.2) * t) * (1 - .05 * flex * t)
            x = cx + (o['curve'] + flex) * t ** 1.8 - o['recurve'] * max(0, t - .78) ** 1.5 * 9
            pts.append((x + .5, y + .5))
        sk.sweep(pts, lambda t: (1.05 - .45 * t, 1.05 - .45 * t), k='W')
        tips.append(pts[-1])
        if o.get('spikes'):
            mid = pts[int(n * .55)]
            sk.set(mid[0] - 2, mid[1], 'K')
            sk.set(mid[0] - 3, mid[1] + sgn, 'K')
    sk.rect(cx - 1, cy - 2, cx + 1, cy + 2, 'L')                     # wrapped grip
    sk.rect(cx - 1, cy - 3, cx + 1, cy - 3, 'B')
    sk.rect(cx - 1, cy + 3, cx + 1, cy + 3, 'B')
    if o.get('bands'):
        for sgn in (-1, 1):
            sk.rect(cx, cy + sgn * 7, cx + 1, cy + sgn * 7, 'B')
    (tx0, ty0), (tx1, ty1) = tips
    nock = (max(tx0, tx1) + draw - .5, cy + .5)
    if draw:
        sk.line(tx0 - .3, ty0, nock[0], nock[1], 's')
        sk.line(tx1 - .3, ty1, nock[0], nock[1], 's')
    else:
        sk.line(tx0 - .3, ty0, tx1 - .3, ty1, 's')
    for (tx, ty) in tips:
        sk.set(tx - .5, ty - .5, 'n')
    if o.get('stars'):
        for (x, y) in ((cx + 1, cy - 9), (cx + 2, cy + 8), (cx + 3, cy - 13), (cx + 2, cy + 12)):
            if sk.get(x, y) == 'W':
                sk.set(x, y, '*')
    sk.text(['yz'], cx - 1, cy)
    L = gun_legend('iron', o['wood'], o['fit'], o['gem'], grip=o['wrap'], glow=10,
                   depth=dict(wood=.75, fit=.95, grip=1.0))
    L['L'] = auto(1.0, 'wrap')
    L['K'] = auto(.5, 'lock')
    L['s'] = (tone(o['string'], 4), .12, 'string', 9 if o.get('glow_string') else 0)
    L['n'] = (tone(o['nock'], 3), .6, 'nock')
    L['*'] = (tone('veil', 5), .8, 'star', 14)
    c = Canvas(W, H)
    c.stamp(sk.rows(), 0, 0, L)
    autoshade(c, 'wood', o['wood'], 'bone' if o['wood'] in ('bone', 'snow') else 'wood', grain=o['wood'] == 'wood')
    autoshade(c, 'wrap', o['wrap'], 'cloth')
    autoshade(c, 'brass', o['fit'], 'metal')
    autoshade(c, 'lock', o['fit'], 'metal')
    return c, (cx + .5, cy + .5), (int(nock[0]), cy)


def arrow_canvas(head='iron', fletch='blood', glow=0):
    """A 17 px arrow pointing to -x: head at the left, fletching at the right (the nock)."""
    c = Canvas(17, 3)
    for x in range(2, 17):
        c.put(x, 1, tone('wood', 4 if x % 5 else 3), .3, 'shaft')
    for (x, y) in ((0, 1), (1, 0), (1, 1), (1, 2)):
        c.put(x, y, tone(head, 4 if y < 2 else 3), .25, 'head', glow)
    for (x, y) in ((14, 0), (15, 0), (14, 2), (15, 2), (16, 1)):
        c.put(x, y, tone(fletch, 4 if y == 0 else 3), .12, 'fletch')
    return c


def bow(id):
    o = BOWS[id]
    base, gp, _ = bow_canvas(o, None)
    m = Model(64)
    org = place(base, gp, m)
    arrow = arrow_canvas()
    states = {}
    for i in range(3):
        c, _, nock = bow_canvas(o, i)
        sm = Model(64)
        sm.layer(c, *org)
        sm.layer(arrow, org[0] + nock[0] - 16, org[1] - nock[1] + 1, 8.0)
        states['_pulling_%d' % i] = sm
    fp = min(1.0, 24.0 / o['h'])
    tw = {'firstperson_righthand': ([0, 0, 0], [0, 0, 0], fp), 'thirdperson_righthand': ([0, 0, 0], [0, 0, 0], min(1.0, 27.0 / o['h']))}
    w = Weapon(id, m, to_model(org, gp), 'bow', states=states, tweak=tw,
               sockets=[to_model(org, (gp[0], gp[1] - 3)), to_model(org, (gp[0], gp[1] + 3))])
    if o.get('stars'):
        w.model.anim = (base, sparkle_frames())
        for sm in states.values():
            sm.anim = (sm.layers[0][0], sparkle_frames())
    return w


def sparkle_frames(n=8):
    def fn(c, i):
        out = {}
        for (x, y), m in c.mat.items():
            if m == 'star':
                ph = (i + x * 5 + y * 3) % n
                out[x, y] = tone('veil', [5, 4, 3, 2, 2, 3, 4, 5][ph])
        return out
    return dict(frames=n, frametime=3, fn=fn)


# =================================================================== crossbows
CROSSBOWS = {
    'hunters_crossbow': dict(wood='wood', prod='iron', fit='blackiron', string='bone', gem='opal', bolt='iron'),
    'gehenite_arbalest': dict(wood='obsid', prod='violet', fit='ichor', string='ichor', gem='ichor', bolt='ichor',
                              heavy=True, glow=True),
}


def crossbow_stock(o):
    """Top view, forward is up: stock with a bolt groove, nut, butt, stirrup and prod bindings."""
    heavy = o.get('heavy')
    W, H = 23, 30
    cx = 11
    sk = Sketch(W, H)
    sk.rect(cx - 1, 4, cx + 1, 21, 'W')
    sk.rect(cx - 2, 20, cx + 2, 28, 'W')
    sk.rect(cx - 1, 27, cx + 1, 29, 'W')
    sk.rect(cx, 7, cx, 18, 'g')
    sk.rect(cx - 1, 18, cx + 1, 19, 'B')
    sk.rect(cx - 2, 28, cx + 2, 28, 'B')
    sk.text(['.BBB.', 'B...B', 'B...B'], cx - 2, 0)
    sk.rect(cx - 1, 4, cx + 1, 6, 'B')
    if heavy:
        for y in (9, 14):
            sk.set(cx - 2, y, 'K')
            sk.set(cx + 2, y, 'K')
    sk.text(['yz'], cx - 1, 22)
    L = gun_legend(o['prod'], o['wood'], o['fit'], o['gem'], glow=10, depth=dict(wood=1.0, metal=.55, fit=1.12))
    L['g'] = (tone(o['fit'] if heavy else 'wood', 1), .85, 'groove')
    L['K'] = auto(1.2, 'lock')
    c = Canvas(W, H)
    c.stamp(sk.rows(), 0, 0, L)
    autoshade(c, 'wood', o['wood'], 'wood', grain=True)
    autoshade(c, 'brass', o['fit'], 'metal')
    autoshade(c, 'lock', o['fit'], 'metal')
    u = Canvas(W, H)                                                   # trigger lever below
    for y in range(19, 26):
        u.put(cx, y, tone(o['fit'], 3 if y < 24 else 2), .35, 'lever')
    return c, u, (cx + .5, 5.5), {p for p in c.col}


def crossbow_prod(o, state, stock):
    """The prod and string for one draw state; pixels over the stock ride on its top face."""
    heavy = o.get('heavy')
    W, H, cx = 23, 30, 11
    sk = Sketch(W, H)
    flex = {'standby': 0, 'pulling_0': .6, 'pulling_1': 1.2, 'pulling_2': 1.8}.get(state, 1.8)
    span = 10.5 - .4 * flex
    pts = [(cx + .5 + span * math.sin(math.radians(a)), 5.2 + (2.2 + flex) * (1 - math.cos(math.radians(a))) * 1.6)
           for a in range(-90, 91, 10)]
    sk.sweep(pts, lambda t: (.9 if heavy else .7, .9 if heavy else .7), k='M')
    tips = (pts[0], pts[-1])
    draw = {'standby': None, 'pulling_0': 9.5, 'pulling_1': 13.5}.get(state, 18)
    if draw is None:
        sk.line(tips[0][0], tips[0][1] + .6, tips[1][0], tips[1][1] + .6, 's')
    else:
        for t in tips:
            sk.line(t[0], t[1] + .5, cx + .5, draw + .5, 's')
    L = gun_legend(o['prod'], o['wood'], o['fit'], o['gem'], depth=dict(metal=.55))
    L['s'] = (tone(o['string'], 4), .14, 'string', 8 if o.get('glow') else 0)
    c = Canvas(W, H)
    c.stamp(sk.rows(), 0, 0, L)
    autoshade(c, 'metal', o['prod'], 'metal')
    for p in list(c.col):
        if p in stock:
            if c.mat[p] == 'string':
                c.dep[p] = (.95, 1.12)
            else:
                c.clear(*p)
    return c


def crossbow_load(o, kind):
    """A bolt or a firework rocket lying in the groove, pointing up (forward)."""
    if kind == 'arrow':
        c = Canvas(3, 17)
        for y in range(2, 17):
            c.put(1, y, tone('wood', 4 if y % 5 else 3), (.9, 1.3), 'bolt')
        for (x, y) in ((1, 0), (0, 1), (1, 1), (2, 1)):
            c.put(x, y, tone(o['bolt'], 4 if y == 0 else 3), (.9, 1.25), 'head', 8 if o.get('glow') else 0)
        for (x, y) in ((0, 15), (2, 15), (0, 16), (2, 16)):
            c.put(x, y, tone('blood', 4), (.95, 1.15), 'fletch')
    else:
        c = Canvas(3, 14)
        for y in range(2, 11):
            for x in range(3):
                c.put(x, y, tone('blood', 4 if x == 0 else 3 if x == 1 else 2), (.9, 1.7), 'rocket')
            if y in (4, 8):
                for x in range(3):
                    c.put(x, y, tone('parch', 4 - x), (.9, 1.75), 'rocket')
        for (x, y) in ((1, 0), (0, 1), (1, 1), (2, 1)):
            c.put(x, y, tone('crimson', 4), (.9, 1.6), 'cap')
        for y in range(11, 14):
            c.put(1, y, tone('wood', 3), (.9, 1.2), 'stick')
    return c


def crossbow(id):
    o = CROSSBOWS[id]
    stock, under, gp, mask = crossbow_stock(o)
    m = Model(64)
    org = place(stock, gp, m)
    m.layer(under, org[0], org[1], 8 - 1.4)
    m.layer(crossbow_prod(o, 'standby', mask), *org)
    states = {}
    loads = {'arrow': crossbow_load(o, 'arrow'), 'firework': crossbow_load(o, 'firework')}
    for st in ('pulling_0', 'pulling_1', 'pulling_2', 'arrow', 'firework'):
        sm = Model(64)
        sm.layer(stock, *org)
        sm.layer(under, org[0], org[1], 8 - 1.4)
        sm.layer(crossbow_prod(o, st, mask), *org)
        if st in loads:
            sm.layer(loads[st], org[0] + 10, org[1] - (1 if st == 'arrow' else 3))
        states['_' + st] = sm
    return Weapon(id, m, to_model(org, gp), 'crossbow', states=states,
                  sockets=[to_model(org, (11.5, 22.5)), to_model(org, (11.5, 26.5))])


# =================================================================== signature weapons
def sized(length, fp=23.0, tp=30.0):
    """Hand transforms for a sword-like weapon of a given length (vanilla's sword is about 20):
    vanilla's hold in third person, scaled down when long; in first person the blade stands a
    little more upright and leans toward the crosshair so the whole of it stays on screen."""
    return {'firstperson_righthand': aim(HANDHELD, rz(-45), 'firstperson_righthand', (-.12, .95, .12), (.5, 0, .8),
                                         min(1.0, fp / length), (-1.5, .5, 0)),
            'thirdperson_righthand': ([0, 0, 0], [0, 0, 0], min(1.0, tp / length))}


def blade_weapon(id, c, sockets_px=None, k=1.0, grip_px=None, kind='sword', tweak=None):
    m = Model(64)
    gp = grip_px or grip_of(c)
    org = place(c, gp, m)
    socks = [to_model(org, p) for p in sockets_px] if sockets_px else guard_sockets(c, org)
    x0, y0, x1, y1 = c.bounds()
    return Weapon(id, m, to_model(org, gp), kind, k=k, sockets=socks, tweak=tweak or sized(y1 - y0))


def carrion_sickle():
    sk = Sketch(20, 26)
    path = arc(11.5, 10, 7.2, 205, -25, 30)
    sk.sweep(path, lambda t: (.6, 0.5 + 2.6 * math.sin(min(1, (1 - t) * 1.15) * math.pi) ** .8), spine='right')
    sk.sweep(path, lambda t: (.75, -.1) if .05 < t < .92 else (0, 0), k='g')
    sk.rect(4, 13, 5, 14, 'a')                            # the tang collar
    sk.text(['dcb', 'cba'], 4, 14)
    for y in range(16, 24):
        sk.set(4, y, 'w' if y % 2 else 'k')
        sk.set(5, y, 'x' if y % 2 else 'i')
    sk.text(['qoq', 'pyz', '.b.'], 4, 23)
    L = legend('bone', 'shroud', 'venom', 3)
    L['g'] = (tone('venom', 4), .27, 'edge', 11)
    c = Canvas(20, 26)
    c.stamp(sk.rows(), 0, 0, L)
    shade_blade(c, 'rot', 'venom', 3)
    return blade_weapon('carrion_sickle', c, [(5.5, 14.5), (5.0, 24.5), (15.5, 4.5)], tweak=sized(18))


def grave_greatsword():
    rows = ['.......#.......', '......###......', '.....##f##.....']
    for i in range(26):
        rows.append('....##' + ('r' if i % 4 == 1 else 'f') + 'f' + ('r' if i % 4 == 3 else 'f') + '##....')
    rows = [r[:15].ljust(15, '.') for r in rows]
    rows = rows[:3] + ['.....##fff##...'.replace('fff', 'f' * 3)[:15]] + rows[4:]
    rows += ['....#######....',
             '..c.#######.b..',
             'edddddddddddcbb',
             'b.bc.ccccc..a.a',
             'a....kjji....a.',
             '.....xwwx......',
             '.....kjji......',
             '.....xwwx......',
             '.....kjji......',
             '.....xwwx......',
             '.....kjji......',
             '....bdddcb.....',
             '....dqooqb.....',
             '....pyzzvb.....',
             '....bqqqpa.....',
             '.....bbbb......']
    rows = [r.ljust(15, '.')[:15] for r in rows]
    c = Canvas(15, len(rows))
    c.stamp(rows, 0, 0, legend('pewter', 'oxblood', 'crimson', 4))
    shade_blade(c, 'blackiron', 'crimson', 4, runes_from=0, rune_tone='crimson', rune_glow=13)
    w = blade_weapon('grave_greatsword', c, tweak=sized(len(rows), 24, 32))
    w.model.anim = (c, pulse_runes('crimson'))
    return w


def pulse_runes(gem, n=10):
    def fn(c, i):
        out = {}
        for (x, y), m in c.mat.items():
            if m == 'rune':
                a = .5 + .5 * math.sin((i / n + y * .05) * math.pi * 2)
                out[x, y] = blend(tone(gem, 3), tone(gem, 5), a)
        return out
    return dict(frames=n, frametime=2, fn=fn)


def moonclaw():
    sk = Sketch(17, 23)
    claws = (((4.5, 12), (3.0, 7), (3.6, 1.5)), ((8.5, 12), (8.3, 6), (9.2, 0.2)), ((12.5, 12), (13.4, 7), (14.6, 2.0)))
    for path in claws:
        sk.sweep(list(path), lambda t: (1.9 - 1.5 * t, 1.2 - .9 * t), spine='left')
        sk.sweep(list(path), lambda t: (-.1, .7) if .12 < t < .95 else (0, 0), k='g')
    sk.rect(2, 11, 14, 12, 'M')                            # knuckle plate
    sk.rect(3, 13, 13, 21, 'L')                            # the bracer around the hand
    for y in (14, 20):
        sk.rect(3, y, 13, y, 'B')
    sk.text(['.yz.', 'yzzy', '.vy.'], 7, 15)
    L = gun_legend('steel', 'fur', 'silver', 'spirit', depth=dict(metal=1.5, fit=2.0))
    L['L'] = auto(1.9, 'cuff')
    L['M'] = auto(1.6, 'metal')
    L['g'] = (tone('glass', 4), .27, 'edge', 9)
    for k in 'uvyz':
        L[k] = (L[k][0], 2.1, 'gem', L[k][3])
    c = Canvas(17, 23)
    c.stamp(sk.rows(), 0, 0, L)
    shade_blade(c, 'moon', 'spirit', 4)
    autoshade(c, 'cuff', 'fur', 'cloth')
    autoshade(c, 'metal', 'steel', 'metal')
    autoshade(c, 'brass', 'silver', 'metal')
    return blade_weapon('moonclaw', c, [(8.5, 16.5), (4.5, 11.5), (12.5, 11.5)], grip_px=(8.5, 17.0),
                        tweak=sized(17))


def ripper_cleaver():
    rows = '''
..sssssssss..
..s########..
..s#..######.
..s#..######.
..s#########.
..s#########.
..s#########.
..s########..
..s########..
..s#######...
..s######....
..s#####.....
..s####......
..sddcb......
..dccbba.....
...kji.......
...xwx.......
...kji.......
...xwx.......
...kji.......
...xwx.......
..dqoqb......
..pyzvp......
...bbb.......'''
    c = Canvas(13, 25)
    c.stamp(grid_rows(rows), 0, 0, legend('bone', 'tan', 'blood', 3))
    shade_blade(c, 'steel', 'blood', 3)
    # old blood on the edge and the flat
    for (x, y) in ((11, 3), (11, 4), (10, 5), (11, 6), (9, 8), (10, 7), (7, 10), (8, 9), (6, 3), (7, 4), (9, 2)):
        if c.mat.get((x, y)) == 'blade':
            c.recolour(x, y, tone('blood', 3 if (x + y) % 2 else 4))
    return blade_weapon('ripper_cleaver', c, [(4.5, 14.5), (4.0, 22.5), (5.5, 13.5)], tweak=sized(22))


def staff_head_cage(m, org, cx, cy, r, ramp_name, gem, glow):
    """Two curved prongs on the perpendicular plane so the head is a cage, not a cut-out."""
    c = Canvas(12, 14)
    sk = Sketch(12, 14)
    sk.sweep(arc(6, 7.5, r, 200, 340, 10), lambda t: (.6, .6), k='M')
    sk.sweep(arc(6, 7.5, r, 20, 160, 10), lambda t: (.6, .6), k='M')
    L = gun_legend(ramp_name, 'wood', ramp_name, gem, depth=dict(metal=.55))
    c.stamp(sk.rows(), 0, 0, L)
    autoshade(c, 'metal', ramp_name, 'metal')
    m.layer(c, 8 - 6, org[1] - cy + 7.5, org[0] + cx, plane='zy')


def hemomancer_staff():
    H = 46
    sk = Sketch(16, H)
    cx = 7
    shaft(sk, cx, 12, H - 3, wraps=[(28, 34)])
    for y in (16, 22, 38):
        sk.rect(cx - 1, y, cx + 2, y, 'a' if y != 22 else 'c')
    # head: a ring of dark silver around a blood orb, horns curling up
    sk.sweep(arc(cx + 1, 6.5, 5.2, -70, 250, 34), lambda t: (.7, .7), k='M')
    sk.disc(cx + 1, 6.5, 2.7, 'z')
    sk.disc(cx + .6, 6.0, 1.6, 'Z')
    sk.text(['.dcb.', 'dcbba', '.cba.'], cx - 1, 11)
    sk.text(['d.', 'c.', '.c'], cx - 4, 0)
    sk.text(['.b', '.b', 'b.'], cx + 4, 0)
    sk.text(['.dqob.', '.pyzb.', '..bb..'], cx - 1, H - 3)
    L = pole_legend('sable', 'silver', 'ink', 'garnet', glow=12)
    L['M'] = auto(.75, 'metal')
    L['z'] = (tone('garnet', 4), 1.6, 'orb', 14)
    L['Z'] = (tone('garnet', 5), 1.75, 'orb', 15)
    c = Canvas(16, H)
    c.stamp(sk.rows(), 0, 0, L)
    autoshade(c, 'metal', 'silver', 'metal')
    m = Model(64)
    gp = (cx + 1.0, 33.0)
    org = place(c, gp, m)
    staff_head_cage(m, org, cx + 1, 6.5, 5.2, 'silver', 'garnet', 12)
    w = Weapon('hemomancer_staff', m, to_model(org, gp), 'sword',
               sockets=[to_model(org, p) for p in ((cx + 1, 12.5), (cx + 1, 22.5), (cx + 1, 38.5))],
               tweak=long_hold(tp_scale=.85, fp_scale=.62))
    w.model.anim = (c, orb_frames('garnet'))
    return w


def orb_frames(gem, n=12):
    def fn(c, i):
        out = {}
        for (x, y), m in c.mat.items():
            if m == 'orb':
                a = .5 + .5 * math.sin((i / n) * math.pi * 2 + (x + y) * .6)
                out[x, y] = blend(tone(gem, 3), tone(gem, 5), a)
        return out
    return dict(frames=n, frametime=2, fn=fn)


def moonhowl_glaive():
    H = 48
    sk = Sketch(16, H)
    cx = 7
    shaft(sk, cx, 17, H - 3, wraps=[(31, 37)])
    path = [(cx + 1.0, 17.0), (cx + .6, 11.0), (cx + 1.6, 5.0), (cx + 3.6, 0.6)]
    sk.sweep(path, lambda t: (2.6 * (1 - t) ** .5 + .4, 1.4 * (1 - t) ** .7 + .45), spine='right', fuller=-.6,
             frange=(.1, .72), runes=(.3, .55))
    sk.text(['e.......c', '.dc...cb.', '..dcccb..', '...cba...'], cx - 3, 14)    # crescent guard
    sk.text(['yz'], cx, 16)
    sk.text(['.dqob.', '.pyzb.', '..bb..'], cx - 1, H - 3)
    L = pole_legend('nightblue', 'silver', 'pewter', 'glass', glow=11)
    c = Canvas(16, H)
    c.stamp(sk.rows(), 0, 0, L)
    shade_blade(c, 'silver', 'glass', 4, rune_tone='glass')
    m = Model(64)
    gp = (cx + 1.0, 35.0)
    org = place(c, gp, m)
    return Weapon('moonhowl_glaive', m, to_model(org, gp), 'sword',
                  sockets=[to_model(org, p) for p in ((cx + 1, 16.5), (cx - 2, 14.5), (cx + 4, 14.5))],
                  tweak=long_hold(tp_scale=.8, fp_scale=.6))


def thornroot_staff():
    H = 46
    sk = Sketch(18, H)
    cx = 8
    # a gnarled shaft that wanders a little, with thorns
    pts = [(cx + 1 + .8 * math.sin(y * .35), y) for y in range(10, H - 1, 2)]
    sk.sweep(pts, lambda t: (1.15, 1.15), k='W')
    for y in range(14, H - 4, 5):
        side = 1 if (y // 5) % 2 else -1
        x = cx + 1 + .8 * math.sin(y * .35) + side * 2
        sk.set(x, y, 't')
        sk.set(x + side, y - 1, 't')
    # roots cradling the heartgem
    for a0, a1 in ((200, 330), (-30, 100), (120, 250)):
        sk.sweep(arc(cx + 1.5, 6.5, 4.6, a0, a1, 10), lambda t: (.8 - .4 * t, .8 - .4 * t), k='W')
    sk.disc(cx + 1.5, 6.5, 2.4, 'z')
    sk.disc(cx + 1.1, 6.0, 1.2, 'Z')
    sk.text(['.l', 'll', 'l.'], cx - 4, 9)
    sk.text(['l.', 'll', '.l'], cx + 6, 11)
    sk.rect(cx, 30, cx + 2, 36, 'L')
    L = gun_legend('bark', 'bark', 'bone', 'venom', depth=dict(wood=.95))
    L['L'] = auto(1.05, 'wrap')
    L['t'] = (tone('bone', 4), .4, 'thorn')
    L['l'] = (tone('moss', 4), .2, 'leaf')
    L['z'] = (tone('venom', 4), 1.45, 'orb', 13)
    L['Z'] = (tone('venom', 5), 1.6, 'orb', 15)
    c = Canvas(18, H)
    c.stamp(sk.rows(), 0, 0, L)
    autoshade(c, 'wood', 'bark', 'wood', grain=True)
    autoshade(c, 'wrap', 'moss', 'cloth')
    m = Model(64)
    gp = (cx + 1.5, 33.0)
    org = place(c, gp, m)
    w = Weapon('thornroot_staff', m, to_model(org, gp), 'sword',
               sockets=[to_model(org, p) for p in ((cx + 1.5, 11.5), (cx + 1.5, 29.5), (cx + 1.5, 37.5))],
               tweak=long_hold(tp_scale=.85, fp_scale=.62))
    w.model.anim = (c, orb_frames('venom'))
    return w


def sunlance():
    H = 48
    sk = Sketch(14, H)
    cx = 6
    shaft(sk, cx, 15, H - 3, wraps=[(32, 38)])
    for y in (20, 27, 42):
        sk.rect(cx - 1, y, cx + 2, y, 'c')
    # a flame-shaped head over a sun disc
    sk.sweep([(cx + 1.0, 15.0), (cx + 1.0, 8.0), (cx + 1.6, 3.0), (cx + 1.0, 0.2)],
             lambda t: (2.4 * math.sin(min(1, (1 - t) * 1.5) * math.pi * .5) + .3,
                        2.0 * math.sin(min(1, (1 - t) * 1.5) * math.pi * .5) + .3), fuller=0, frange=(.15, .7),
             runes=(.35,))
    sk.disc(cx + 1, 14.5, 2.6, 'a')
    sk.disc(cx + 1, 14.5, 1.3, 'z')
    for (dx, dy) in ((-4, 0), (4, 0), (-3, -3), (3, -3), (-3, 3), (3, 3)):
        sk.set(cx + 1 + dx - (dx > 0), 14 + dy, 'e')
    sk.text(['.dqob.', '.pyzb.', '..bb..'], cx - 1, H - 3)
    L = pole_legend('tan', 'gold', 'leather', 'opal', glow=12)
    L['a'] = (tone('gold', 3), 1.05, 'guard')
    L['z'] = (tone('opal', 5), 1.2, 'gem', 14)
    c = Canvas(14, H)
    c.stamp(sk.rows(), 0, 0, L)
    shade_blade(c, 'sun', 'opal', 4, runes_from=0, rune_tone='opal')
    autoshade(c, 'guard', 'gold', 'polish')
    for p, m_ in c.mat.items():                      # the sun-steel blade glows faintly
        if m_ == 'blade':
            c.glow[p] = 6
    m = Model(64)
    gp = (cx + 1.0, 35.5)
    org = place(c, gp, m)
    return Weapon('sunlance', m, to_model(org, gp), 'sword',
                  sockets=[to_model(org, p) for p in ((cx + 1, 14.5), (cx + 1, 20.5), (cx + 1, 27.5))],
                  tweak=long_hold(tp_scale=.8, fp_scale=.58))


def twin_kukris():
    art = BLADE_ART['nightblade']
    rows = grid_rows(art['grid'])
    for t in (2, 3):
        for r, line in art['tiers'][t].items():
            rows[r] = overlay(rows[r], line)
    c = Canvas(11, len(rows))
    c.stamp(rows, 0, 0, legend('blood', 'sable', 'crimson', 3))
    shade_blade(c, 'pewter', 'crimson', 3, rune_tone='crimson')
    m = Model(64)
    gp = grip_of(c)
    org = place(c, gp, m)
    g = to_model(org, gp)
    m.layers = []
    # One dagger per model: the pair splits at runtime (DuelClient draws the second in the empty hand).
    m.layer(c, org[0], org[1], 8.0)
    return Weapon('twin_kukris', m, g, 'sword', sockets=guard_sockets(c, org), tweak=sized(len(rows) * 1.3))


def silver_brand():
    art = BLADE_ART['dawn']
    rows = grid_rows(art['grid'])
    for r, line in art['tiers'][2].items():
        rows[r] = overlay(rows[r], line)
    c = Canvas(13, len(rows))
    c.stamp(rows, 0, 0, legend('gold', 'leather', 'rose', 2))
    shade_blade(c, 'silver', 'rose', 2)
    return blade_weapon('silver_brand', c)


# =================================================================== the sigil tome
def tome_images():
    teal, gold, parch = 'teal', 'gold', 'parch'
    front = Image.new('RGBA', (10, 13))
    for y in range(13):
        for x in range(10):
            lv = 3
            if x == 0 or y == 0:
                lv = 4
            if x == 9 or y == 12:
                lv = 2
            if (x * 3 + y * 7) % 11 == 0 and 0 < x < 9 and 0 < y < 12:
                lv = 2                                     # tooled leather grain
            front.putpixel((x, y), tone(teal, lv))
    for (x, y) in ((0, 0), (1, 0), (0, 1), (9, 0), (8, 0), (9, 1), (0, 12), (1, 12), (0, 11), (9, 12), (8, 12), (9, 11)):
        front.putpixel((x, y), tone(gold, 4 if y < 6 else 3))
    for x in range(1, 9):                                  # gilt border lines
        front.putpixel((x, 1), tone(teal, 1))
        front.putpixel((x, 11), tone(teal, 1))
    back = front.copy()
    spine = Image.new('RGBA', (4, 13))
    for y in range(13):
        for x in range(4):
            spine.putpixel((x, y), tone(teal, 3 if x in (1, 2) else 2))
        if y in (2, 6, 10):
            for x in range(4):
                spine.putpixel((x, y), tone(gold, 4 if x < 2 else 3))
    edge = Image.new('RGBA', (3, 12))                     # page fore-edge
    for y in range(12):
        for x in range(3):
            edge.putpixel((x, y), tone(parch, 4 if y % 2 else 3))
    top = Image.new('RGBA', (9, 3))
    for y in range(3):
        for x in range(9):
            top.putpixel((x, y), tone(parch, 4 if x % 3 else 3))
    sigil = Image.new('RGBA', (8, 9))
    ring = [(2, 0), (3, 0), (4, 0), (5, 0), (1, 1), (6, 1), (0, 2), (7, 2), (0, 3), (7, 3), (0, 4), (7, 4), (0, 5), (7, 5),
            (0, 6), (7, 6), (1, 7), (6, 7), (2, 8), (3, 8), (4, 8), (5, 8)]
    glyph = [(3, 2), (4, 2), (3, 3), (4, 3), (2, 4), (3, 4), (4, 4), (5, 4), (3, 5), (4, 5), (3, 6), (4, 6), (1, 4), (6, 4)]
    for p in ring:
        sigil.putpixel(p, tone('spirit', 4))
    for p in glyph:
        sigil.putpixel(p, tone('spirit', 5))
    return dict(front=front, back=back, spine=spine, edge=edge, top=top, sigil=sigil), ring, glyph


def sigil_tome():
    ims, ring, glyph = tome_images()
    m = Model(32)
    m.images.update(ims)
    ox, oy, oz = 3, 1.5, 6
    teal_edge = tone('teal', 2)
    gold = tone('gold', 4)
    gold_d = tone('gold', 3)

    def B(a, b, faces, glow=0):
        m.box([a[0] + ox, a[1] + oy, a[2] + oz], [b[0] + ox, b[1] + oy, b[2] + oz], faces, glow=glow)

    edge = {f: teal_edge for f in ('up', 'down', 'east', 'west')}
    B((0, 0, 0), (10, 13, .75), dict(edge, north=('back', 10, 0, 0, 13), south=teal_edge))
    B((0, 0, 3.25), (10, 13, 4), dict(edge, south=('front', 0, 0, 10, 13), north=teal_edge))
    B((-.6, 0, -.1), (.4, 13, 4.1), dict(west=('spine', 0, 0, 4, 13), up=teal_edge, down=teal_edge,
                                         north=teal_edge, south=teal_edge, east=teal_edge))
    B((.4, .5, .75), (9.6, 12.5, 3.25), dict(east=('edge', 0, 0, 3, 12), up=('top', 0, 0, 9, 3),
                                             down=('top', 0, 0, 9, 3)))
    # clasp strap wrapping the fore-edge, with a lock plate
    B((9.4, 5.5, -.15), (10.3, 7.5, 4.15), dict(east=gold_d, up=gold, down=gold_d, north=gold_d, south=gold_d))
    B((7.6, 5.2, 4.0), (9.9, 7.8, 4.3), dict(south=gold, up=gold, down=gold_d, west=gold, east=gold_d))
    # gilt corner bosses on the front
    for (x, y) in ((0, 0), (8.6, 0), (0, 11.6), (8.6, 11.6)):
        B((x, y, 4.0), (x + 1.4, y + 1.4, 4.18), dict(south=gold, up=gold, down=gold_d, west=gold, east=gold_d))
    # the sigil: a glowing inlay on the cover
    B((1, 2, 4.0), (9, 11, 4.06), dict(south=('sigil', 0, 0, 8, 9)), glow=13)
    B((1, 2, -.06), (9, 11, 0), dict(north=('sigil', 8, 0, 0, 9)), glow=13)     # and on the back cover
    m.anim = ('image', 'sigil', glyph_frames(ring, glyph))
    grip = (ox + 0, oy + 4.0, oz + 2)
    hold = {
        'thirdperson_righthand': aim(HANDHELD, IDENT, 'thirdperson_righthand', (0, 1, .15), (0, -.15, 1), 1.0),
        'firstperson_righthand': aim(HANDHELD, IDENT, 'firstperson_righthand', (-.05, 1, .15), (1, 0, -.55), 1.05,
                                     (-6, 2.5, 0)),
    }
    socks = [(ox + 5, oy + 6.5, oz + 4.2), (ox + 1.5, oy + 11.5, oz + 4.2), (ox + 8.5, oy + 1.5, oz + 4.2)]
    return Weapon('sigil_tome', m, grip, 'gun', sockets=socks, tweak=hold)


def glyph_frames(ring, glyph, n=12):
    def fn(img, i):
        out = img.copy()
        for k, (x, y) in enumerate(ring):
            a = .5 + .5 * math.sin((i / n - k / len(ring)) * math.pi * 2)
            out.putpixel((x, y), blend(tone('spirit', 3), tone('spirit', 5), a))
        b = .5 + .5 * math.sin(i / n * math.pi * 4)
        for (x, y) in glyph:
            out.putpixel((x, y), blend(tone('spirit', 4), (240, 255, 250, 255), b * .7))
        return out
    return dict(frames=n, frametime=2, fn=fn)


# =================================================================== Bjornheim greataxes
def _in_poly(x, y, pts):
    c, j = False, len(pts) - 1
    for i in range(len(pts)):
        (xi, yi), (xj, yj) = pts[i], pts[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            c = not c
        j = i
    return c


def bjorn_axe(tier):
    """The Bjornheim greataxes, upright: tier 0-4 are the Thrall's to High Jarl's axes, 5 the Skullsplitter. The head
    is the one tools/lineage.py draws for the icon (same polygons), stood up: the haft is two pixels wide, the bit
    reaches right, the poll is short, the beard hooks down; a bronze spike crowns the haft and a woad tassel hangs
    from the collar. Runes glow from the third tier on."""
    from lineage import AXE_HEADS_BIG as AXE_HEADS, AXE_TIERS, BRONZE, FIRE, OAK, WOAD, RAMPS as LR
    steel, trim = AXE_TIERS[tier]
    W, H = 14, 35
    sk = Sketch(W, H)
    axis, sb, sp, sy, yc, bc = 5.0, 1.2, .76, .98, 11.5, 3.2
    poly = AXE_HEADS[tier]
    head = set()
    for Y in range(H):
        for X in range(W):
            xc, yc_ = X + .5, Y + .5
            a = 17 + (xc - axis) / (sb if xc > axis else sp)
            b = bc + (yc - yc_) / sy
            if _in_poly(a, b, poly):
                head.add((X, Y))
    top = min(y for _, y in head)
    bot = max(y for _, y in head)
    cx, cy = 7, (top + bot) // 2
    for X, Y in head:
        sk.set(X, Y, '#')
    shaft(sk, 4, bot - 3, H - 5, wraps=[(bot + 5, bot + 11)])            # the haft, wrapped for the hands
    sk.rect(3, bot, 6, bot + 1, 'c')                                     # bronze collar under the head
    sk.set(4, top - 4, 'e')                                              # the spike over the head
    sk.text(['dc', 'cb'], 4, top - 3)
    sk.rect(3, top - 1, 6, top, 'd')
    sk.text(['.dqob.', '.pyzb.', '..bb..'], 3, H - 3)                  # pommel
    sk.rect(3, H - 5, 6, H - 5, 'c')                                     # a bronze ring above the pommel
    for i in range(6):                                                   # the tassel: a woad strip from the collar
        sk.set(7 + (i > 3), bot + 2 + i, 'C' if i % 2 else 'D')
    sk.set(7, bot + 8, 'B')
    if tier >= 2:                                                        # the Algiz rune on the face of the head
        for x, y in [(cx, cy - 1), (cx, cy), (cx, cy + 1), (cx, cy + 2), (cx - 1, cy - 2), (cx + 1, cy - 2)]:
            if sk.get(x, y) == '#':
                sk.set(x, y, 'r')
    if tier == 5:                                                        # the skull: bone in the head, split by a glowing seam
        for j, r in enumerate(['.yzzy.', 'yzzzzv', 'zz00zv', '.zvvz.', '..vv..']):
            for i, k in enumerate(r):
                if k != '.' and sk.get(cx - 3 + i, cy - 2 + j) == '#':
                    sk.set(cx - 3 + i, cy - 2 + j, k)
        for x, y in [(cx, top + 1), (cx, top + 2), (cx, top + 3), (cx, cy - 1), (cx, cy), (cx, cy + 1), (cx + 1, cy + 2), (cx + 1, cy + 3), (cx + 1, cy + 4)]:
            if sk.get(x, y) is not None:
                sk.set(x, y, 'r')
    rune_ramp = FIRE if tier == 4 else WOAD
    L = pole_legend(OAK, trim, 'leather', LR['bone'] if tier == 5 else rune_ramp, glow=0, extra=WOAD,
                    depth=dict(shaft=.95, wrap=1.05, guard=1.1, pommel=1.2, gem=1.9))
    for k, lv in zip('ABCDE', range(1, 6)):
        L[k] = (tone(WOAD, lv), .4, 'cloth')
    c = canvas_from(sk, L, steel=steel, gem=rune_ramp, tier=tier, runes_from=2, rune_tone=rune_ramp,
                    rune_glow=(0, 0, 7, 11, 13, 13)[tier], edge=(.6, 1.3, 2.0))
    m = Model(64)
    gp = (5.0, bot + 9.0)
    org = place(c, gp, m)
    socks = [to_model(org, p) for p in ((cx + .5, cy + .5), (5.0, bot + 1.0), (5.0, bot + 8.0))]
    return Weapon(('skullsplitter' if tier == 5 else TIERS[tier] + 'bjorn_blade'), m, to_model(org, gp), 'sword', sockets=socks,
                  tweak=long_hold(tp_scale=.85, fp_scale=.64))


# =================================================================== registry
def clan_blade(s, tier):
    if s == 'bjorn':
        return bjorn_axe(tier)
    m, g, socks, c = blade(s, tier)
    x0, y0, x1, y1 = c.bounds()
    return Weapon(TIERS[tier] + s + '_blade', m, g, 'sword', sockets=socks, tweak=sized(y1 - y0))


SIGNATURES = {
    'crimson_scythe': lambda: scythe('crimson_scythe'), 'carrion_sickle': carrion_sickle,
    'hemomancer_staff': hemomancer_staff, 'grave_greatsword': grave_greatsword, 'moonclaw': moonclaw,
    'moonhowl_glaive': moonhowl_glaive, 'ripper_cleaver': ripper_cleaver, 'thornroot_staff': thornroot_staff,
    'sunlance': sunlance, 'silver_flintlock': silver_flintlock, 'sigil_tome': sigil_tome, 'twin_kukris': twin_kukris,
    'skullsplitter': lambda: bjorn_axe(5),
}
ARMORY = {
    'reaper_scythe': lambda: scythe('reaper_scythe'), 'sanguine_scythe': lambda: scythe('sanguine_scythe'),
    'gehenite_reaper': lambda: scythe('gehenite_reaper'), 'last_night': lambda: scythe('last_night'),
    'yew_longbow': lambda: bow('yew_longbow'), 'bone_recurve': lambda: bow('bone_recurve'),
    'gehenite_warbow': lambda: bow('gehenite_warbow'), 'starfall_bow': lambda: bow('starfall_bow'),
    'hunters_crossbow': lambda: crossbow('hunters_crossbow'), 'gehenite_arbalest': lambda: crossbow('gehenite_arbalest'),
    'repeating_crossbow': repeating_crossbow, 'double_barrel': double_barrel, 'dragonmouth': dragonmouth,
    'flintlock_pistol': flintlock_pistol, 'pepperbox_revolver': pepperbox_revolver, 'ember_pistol': ember_pistol,
    'eclipse_handcannon': eclipse_handcannon,
}
EXTRA = {'silver_brand': silver_brand, 'blunderbuss': blunderbuss}


def all_weapons():
    out = []
    for t in range(5):
        for s in SETS_ALL:
            out.append(clan_blade(s, t))
    for table in (SIGNATURES, ARMORY, EXTRA):
        for id, fn in table.items():
            w = fn()
            assert w.id == id, (w.id, id)
            out.append(w)
    return out


# =================================================================== output
HELD_MODELS = A / 'models/item/held'
HELD_TEX = A / 'textures/item/held'
METALS = {'blade', 'spine', 'fuller', 'tooth', 'metal', 'metal2', 'brass', 'plate', 'lock', 'guard', 'pommel',
          'accent', 'rib', 'rail', 'head', 'bolthead', 'nock', 'trigger', 'guardloop', 'groove', 'lever', 'cap'}


def specular_of(atlas, packed, models):
    """labPBR map: red smoothness, green F0 (230 metal, 10 dielectric), alpha emission."""
    _, place, sw, seen = packed
    sp = Image.new('RGBA', atlas.size)
    for y in range(atlas.height):
        for x in range(atlas.width):
            if atlas.getpixel((x, y))[3]:
                sp.putpixel((x, y), (70, 10, 0, 0))
    for key, c in seen.items():
        ox, oy = place[('canvas', key)]
        for (x, y), m in c.mat.items():
            g = c.glow.get((x, y), 0)
            if g:
                v = (225, 40, 0, min(254, 60 + g * 12))
            elif m in METALS:
                v = (205 if m in ('blade', 'tooth', 'spine') else 175, 235, 0, 0)
            elif m in ('gem', 'orb', 'star'):
                v = (235, 40, 0, 0)
            else:
                v = (55, 10, 0, 0)
            sp.putpixel((ox + x, oy + y), v)
    for m in models:
        for b in m.boxes:
            if b['glow']:
                for f in b['faces'].values():
                    if isinstance(f[0], str):
                        ix, iy = place[('image', f[0])]
                        for yy in range(int(f[2]), int(f[4])):
                            for xx in range(int(f[1]), int(f[3])):
                                if atlas.getpixel((ix + xx, iy + yy))[3]:
                                    sp.putpixel((ix + xx, iy + yy), (225, 40, 0, 220))
    return sp


def frames_of(w, atlas, packed):
    """Animated atlas frames, or None."""
    _, place, sw, seen = packed
    anims = [m.anim for m in [w.model] + list(w.states.values()) if m.anim]
    if not anims:
        return None, 0
    spec = anims[0][-1]
    n, t = spec['frames'], spec['frametime']
    frames = []
    for i in range(n):
        f = atlas.copy()
        done = set()
        for a in anims:
            if a[0] == 'image':
                name, s = a[1], a[2]
                ix, iy = place[('image', name)]
                f.paste(s['fn'](w.model.images[name], i), (ix, iy))
                continue
            c, s = a
            if id(c) in done:
                continue
            done.add(id(c))
            ox, oy = place[('canvas', id(c))]
            for (x, y), col in s['fn'](c, i).items():
                f.putpixel((ox + x, oy + y), col)
        frames.append(f)
    strip = Image.new('RGBA', (atlas.width, atlas.height * n))
    for i, f in enumerate(frames):
        strip.paste(f, (0, i * atlas.height))
    return strip, t


def socket_gem():
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            d = max(abs(x - 7.5), abs(y - 7.5))
            v = 255 if d < 3 else 225 if d < 5.5 else 175
            if x + y < 9:
                v = 255
            if x + y > 23:
                v = 140
            im.putpixel((x, y), (v, v, v, 255))
    return im


def socket_model(w, i, base_elements, display):
    """A tinted gem stud at the weapon's i-th socket anchor, standing proud of the surface."""
    ax, ay, az = w.sockets[i] if i < len(w.sockets) else (w.sockets[0][0], w.sockets[0][1] - 2 * i, 8)
    z0, z1 = az - .6, az + .6
    for el in base_elements:
        a, b = el['from'], el['to']
        if 'rotation' in el:
            continue
        if a[0] - .01 <= ax <= b[0] + .01 and a[1] - .01 <= ay <= b[1] + .01:
            z0, z1 = min(z0, a[2]), max(z1, b[2])
    s = .85
    el = {'from': r3([ax - s, ay - s, z0 - .18]), 'to': r3([ax + s, ay + s, z1 + .18]),
          'light_emission': 6,
          'faces': {f: {'uv': [4, 4, 12, 12], 'texture': '#gem', 'tintindex': 0} for f in FACE_VERTS}}
    return {'textures': {'gem': no('item/held/socket_gem'), 'particle': no('item/held/socket_gem')},
            'gui_light': 'front', 'elements': [el], 'display': display}


def held_name(w, model_id):
    """Map a 2D model id of this weapon to its 3D counterpart, or None."""
    name = model_id.split(':', 1)[1].split('/', 1)[1]
    if name == w.id or (name.startswith(w.id) and name[len(w.id):] in w.states):
        return no('item/held/' + name)
    return None


def to_3d(node, w):
    """Copy an item model tree with every 2D model swapped for its 3D twin and the flat socket
    overlays swapped for tinted 3D gem studs."""
    if isinstance(node, list):
        return [to_3d(n, w) for n in node]
    if not isinstance(node, dict):
        return node
    t = node.get('type')
    if t == 'minecraft:model':
        held = held_name(w, node['model'])
        if held:
            return dict(node, model=held)
        m = node['model']
        if '/socket_' in m:
            i, = socket_indices(node)
            return dict(node, model=no('item/held/%s_socket_%d' % (w.id, i)))
        raise ValueError(f'{w.id}: no 3D model for {m}')
    return {k: to_3d(v, w) for k, v in node.items()}


def wrap(item, w):
    """Idempotent: an already wrapped definition is rebuilt from its flat (gui) case."""
    model = item['model']
    if (model.get('type') == 'minecraft:select' and model.get('property') == 'minecraft:display_context'
            and model.get('cases') and 'gui' in model['cases'][0].get('when', [])):
        model = model['cases'][0]['model']
    return {'model': {'type': 'minecraft:select', 'property': 'minecraft:display_context',
                      'cases': [{'when': FLAT, 'model': model}], 'fallback': to_3d(copy.deepcopy(model), w)}}


def socket_indices(node):
    """Socket indices used by the flat overlays of an item model tree."""
    found = set()
    if isinstance(node, dict):
        if node.get('type') == 'minecraft:model' and '/socket_' in node.get('model', ''):
            name = node['model'].rsplit('/', 1)[1]
            if name.endswith('_held'):
                name = name[:-5]
            found.add(int(name.rsplit('_', 1)[1]))
        for v in node.values():
            found |= socket_indices(v)
    elif isinstance(node, list):
        for v in node:
            found |= socket_indices(v)
    return found


def write(ws):
    written = set()
    HELD_MODELS.mkdir(parents=True, exist_ok=True)
    HELD_TEX.mkdir(parents=True, exist_ok=True)
    socket_gem().save(HELD_TEX / 'socket_gem.png')
    written.add(HELD_TEX / 'socket_gem.png')
    for w in ws:
        out, packed = build(w)
        atlas = packed[0]
        display = display_for(w)
        tex = no('item/held/' + w.id)
        for suffix, els in out.items():
            j = {'textures': {'t': tex, 'particle': tex}, 'gui_light': 'front', 'elements': els, 'display': display}
            p = HELD_MODELS / (w.id + suffix + '.json')
            put(p, j)
            written.add(p)
        strip, ft = frames_of(w, atlas, packed)
        png = HELD_TEX / (w.id + '.png')
        meta = png.with_suffix('.png.mcmeta')
        spec = specular_of(atlas, packed, [w.model] + list(w.states.values()))
        if strip is not None:
            strip.save(png)
            meta.write_text(json.dumps({'animation': {'frametime': ft, 'interpolate': True}}))
            sps = Image.new('RGBA', strip.size)
            for i in range(strip.height // atlas.height):
                sps.paste(spec, (0, i * atlas.height))
            spec = sps
            written.add(meta)
        else:
            atlas.save(png)
        spec.save(HELD_TEX / (w.id + '_s.png'))
        written |= {png, HELD_TEX / (w.id + '_s.png')}
        # item definition
        ip = A / 'items' / (w.id + '.json')
        item = read(ip)
        wrapped = wrap(item, w)
        for i in sorted(socket_indices(wrapped['model']['cases'][0]['model'])):
            p = HELD_MODELS / ('%s_socket_%d.json' % (w.id, i))
            put(p, socket_model(w, i, out[''], display))
            written.add(p)
        put(ip, wrapped)
    for d in (HELD_MODELS, HELD_TEX):
        for p in d.iterdir():
            if p not in written:
                p.unlink()
    return written


def main():
    ws = all_weapons()
    write(ws)
    states = sum(len(w.states) for w in ws)
    print(f'held: {len(ws)} weapons, {len(ws) + states} 3D models ({states} bow/crossbow states)')
    if '--gallery' in sys.argv:
        gallery(ws, ROOT / 'docs/gallery/held-weapons-0.3.png')


# =================================================================== gallery
def render_third(w, suffix='', size=(150, 210), pose=None):
    out, packed = build(w)
    q = bake({'elements': out[suffix]}, {'t': packed[0]})
    pose = pose or ('crossbow_hold' if w.kind == 'gun' and w.id != 'sigil_tome' else 'item')
    sc = Scene(size[0], size[1], eye=(-3.3, 1.9, 1.7), target=(-0.2, 1.1, 0.6), fov=50, bg=(40, 38, 48))
    third_person(sc, q, display_for(w)['thirdperson_righthand'], pose)
    return sc.img


def label(im, text):
    from PIL import ImageDraw
    d = ImageDraw.Draw(im)
    d.text((5, im.height - 13), text, fill=(235, 225, 210, 255))
    return im


def gallery(ws, path):
    from PIL import ImageDraw
    nb, ns, cols = 5 * len(SETS_ALL), len(SIGNATURES), len(SETS_ALL)
    groups = [('Clan blades: Initiate, Adept, Ascendant, Exalted, Eternal', ws[:nb], cols),
              ('Signature weapons', ws[nb:nb + ns], cols), ('Armory and extras', ws[nb + ns:], cols)]
    cw, ch = 150, 210
    tiles = []
    for title, items, cols in groups:
        tiles.append(('title', title))
        row = []
        for w in items:
            row.append(label(render_third(w, size=(cw, ch)), w.id.replace('_', ' ')))
            if len(row) == cols:
                tiles.append(('row', row))
                row = []
        if row:
            tiles.append(('row', row))
    H = sum(28 if k == 'title' else ch for k, _ in tiles)
    out = Image.new('RGBA', (cw * cols, H), (24, 22, 30, 255))
    d = ImageDraw.Draw(out)
    y = 0
    for k, v in tiles:
        if k == 'title':
            d.text((8, y + 8), v, fill=(255, 210, 150, 255))
            y += 28
        else:
            for i, im in enumerate(v):
                out.paste(im, (i * cw, y))
            y += ch
    path.parent.mkdir(parents=True, exist_ok=True)
    out.convert('RGB').save(path)


if __name__ == '__main__':
    main()
