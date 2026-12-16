"""Regalia: the 3D armour of the twelve bloodlines, five tiers each.

    python tools/regalia.py                 writes blockbench/armor_*.bbmodel, runs blockbench/export.py
                                            and overwrites the tier icons it redraws
    python tools/regalia.py --review DIR    renders every set at every tier (front, 3/4, back) into DIR
    python tools/regalia.py --gallery       writes docs/gallery/armor-3d-0.3.png and gear-0.3.png

Every worn piece gets a rig armor_<tier><set>_<piece> drawn by Dressing on top of the flat
vanilla-layout armour texture. Its top-level bones are the player's parts (head, body, right_arm,
left_arm, right_leg, left_leg) and follow their pose, so the cubes are authored in the part's own
model space: y down, front is -z, the player's right is -x. Every cube sits outside the vanilla
armour shell (outer layer inflated 1.0, legs 0.9, leggings 0.5 and 0.4) so nothing z-fights.

Tiers read as a progression: Initiate wears the flat kit with a single small piece, Adept the
bloodline's signature silhouette, Ascendant the same grown larger and gilded, Exalted Gehena gems
that glow with horns and crests grown out, Eternal white gold and void with wings, halos or
flowing parts. Same Blockbench contract as tools/bosses.py: free format, box UV on a 256x256
texture, no cube rotation; the four clips check.py expects are present but empty (Dressing never
animates). Emissive pixels also go to armor_*_glow.png. Needs Pillow; the renderer needs numpy.
"""
import base64, io, json, math, random, subprocess, sys, uuid, zipfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atelier import RAMPS, mix, ramp  # noqa: E402
from sprites import GEHENA, LEAD, PACT_OF, SETS_ALL, TIERS, VOID, kit, lift  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
BB = ROOT / 'blockbench'
ASSETS = ROOT / 'src/main/resources/assets/noctis'
PIECES = ['helmet', 'chestplate', 'leggings', 'boots']
TIER_NAME = ['Initiate', 'Adept', 'Ascendant', 'Exalted', 'Eternal']
JAR = ROOT / 'build/moddev/artifacts/minecraft-patched-26.1.0.19-beta-merged.jar'

# ---------------------------------------------------------------- colour


def rgb(c):
    if isinstance(c, tuple): return c[:3]
    c = c.lstrip('#')
    return tuple(int(c[k:k + 2], 16) for k in (0, 2, 4))


def hsh(i, j, s):
    return ((i * 73856093) ^ (j * 19349663) ^ (s * 83492791) ^ 0x5bd1e995) & 0xffff


class Mat:
    """A material: a six-step ramp (0 outline .. 5 highlight), a surface kind and its base level."""
    BASE = dict(metal=3, gold=3.2, cloth=2.6, fur=3, leather=2.8, bone=3.4, gem=3.2, glow=3.8, wood=2.6,
                leaf=3, feather=3.4, chain=2.8, void=1.6, membrane=2.4, ice=3.4, scale=2.8, rope=3, rag=2.6)

    def __init__(self, kind, ramp_, emit=None, base=None, name=None):
        self.kind, self.ramp = kind, [rgb(c) for c in ramp(ramp_)]
        self.emit = kind == 'glow' if emit is None else emit
        self.base = Mat.BASE[kind] if base is None else base
        self.name = name or kind + ':' + ','.join('%02x%02x%02x' % c for c in self.ramp)

    def tone(self, lvl):
        lvl = max(0., min(5., round(lvl * 2) / 2))
        a = int(lvl)
        if lvl == a: return self.ramp[a]
        p, q = self.ramp[a], self.ramp[a + 1]
        return tuple((p[k] + q[k]) // 2 for k in range(3))


SIDES = ('front', 'back', 'right', 'left')
FACE_LVL = {'top': .6, 'bottom': -1.2, 'front': 0, 'back': -.2, 'right': .2, 'left': -.2}
CUT = 'cut'


def pattern(m, f, i, j, A, C, s):
    """(level delta, explicit colour or None) for one pixel, or CUT for a transparent one."""
    k, side, h = m.kind, f in SIDES, hsh(i + 3, j + 5, s + 77)
    d, col = 0., None
    if k == 'metal':
        if side and C >= 5 and A >= 2:
            r = (j + s) % 4
            if r == 3 and 0 < j < C - 1: d -= .8
            elif r == 0 and 0 < j: d += .4
        if side and A >= 5 and C >= 5 and i in (1, A - 2) and j in (1, C - 2): d += 1.1
        if (i + 2 * j + s) % 11 == 0 and h % 2: d += .6
        if h % 29 == 0: d -= .6
    elif k == 'gold':
        d += .7 if (i - j + s) % 4 == 0 else 0
        if side and C >= 3: d += (.4, 0, -.3)[j % 3]
        if h % 23 == 0: d -= .6
    elif k == 'cloth':
        if side and A >= 3:
            d += (.45, 0, -.6)[(i + s) % 3]
            if C >= 4 and j == C - 1: d -= .4
        elif f == 'top': d += (.3, 0, -.3)[(i + j + s) % 3]
        if h % 19 == 0: d += .4
    elif k == 'rag':
        if side and C >= 4:
            cut = min((0, 1, 3, 1, 0, 2, 4, 2, 1, 0, 3, 1)[(i * 5 + s * 7) % 12], C // 2)
            if j >= C - cut: return CUT
            if j == C - cut - 1: return -1, None
        if side and A >= 3: d += (.45, 0, -.6)[(i + s) % 3]
    elif k == 'fur':
        if side or f == 'top':
            a, b = (i, j) if side else (j, i)
            off = (b // 3) * 2 + s
            pos = (a + off) % 3
            d = (.6, .1, -.45)[pos]
            if b % 3 == 2 and pos == 2: d -= .45
            if b % 3 == 0 and not pos: d += .4
        if side and C >= 3 and j == C - 1 and (i + s) % 2: return CUT
        if side and C >= 4 and j == C - 2 and (i + s) % 4 == 1: return CUT
    elif k == 'leather':
        d = ((hsh(i // 2, j, s) % 5) - 2) * .15
        if side and A >= 4 and C >= 4 and (j in (1, C - 2)) and i % 2 == 1 and 0 < i < A - 1: d += 1.3
        if h % 23 == 0: d -= .6
    elif k == 'bone':
        if side and C >= 4 and (j + s) % 3 == 2: d -= .8
        if h % 9 == 0: d -= .6
        if side and (i + s) % 3 == 0 and h % 3: d -= .25
        if f == 'top': d += .3
    elif k == 'gem':
        if A >= 2 and C >= 2:
            d = .9 if (i < A / 2 and j < C / 2) else -.8 if (i >= A / 2 and j >= C / 2) else 0
            if i == 0 and j == 0: d = 1.8
        else: d = .6
    elif k == 'glow':
        if A > 2 and C > 2:
            d = 1.2 if min(i, A - 1 - i, j, C - 1 - j) >= 1 else -.3
        else: d = .5 if (i + j) % 2 == 0 else 0
    elif k == 'wood':
        if side and (i + s) % 3 == 0: d -= .8
        if side and (j + hsh(i, 1, s)) % 5 == 0: d += .5
        if h % 31 == 0: d -= .8
    elif k == 'leaf':
        d = (.6, 0, -.5, .2)[(i + 2 * j + s) % 4]
        if side and C >= 3 and j == C - 1 and (i + s) % 2: return CUT
    elif k == 'feather':
        if side:
            if A >= 3: d += (.6, .1, -.5)[(i + s) % 3]
            if C >= 3 and j == C - 1 and (i + s) % 2: return CUT
            if C >= 4 and (j + i) % 4 == 0: d -= .4
        else: d += .3
    elif k == 'chain':
        d = .6 if (i + j + s) % 2 == 0 else -.6
        if side and C >= 3 and j % 2 == 1 and (i + s) % 2 == 0: d -= .5
    elif k == 'void':
        if h % 13 == 0: d += 2.2
        elif h % 7 == 0: d += .8
    elif k == 'membrane':
        if side and A >= 3 and (i + s) % 4 == 1: d -= .9
        if side: d += .5 - 1.1 * j / max(1, C)
        if side and C >= 4 and A >= 2:
            cut = (0, 1, 2, 1)[(i + s) % 4]
            if j >= C - cut: return CUT
    elif k == 'ice':
        d = 1.2 if (i + j + s) % 5 == 0 else -.5 if (i - j + s) % 7 == 0 else 0
        if side and j == 0: d += .5
    elif k == 'scale':
        r = (i + (j // 2) % 2) % 2
        d = (.6 if j % 2 == 0 else -.4) if r == 0 else (-.2 if j % 2 == 0 else -.9)
    elif k == 'rope':
        d = .7 if (i + j + s) % 3 == 0 else -.5 if (i + j + s) % 3 == 2 else 0
    return d, col


class Box:
    __slots__ = ('bone', 'm', 'x', 'y', 'z', 'w', 'h', 'd', 'o', 'key', 'uv')

    def __init__(self, bone, m, x, y, z, w, h, d, o):
        self.bone, self.m, self.x, self.y, self.z, self.w, self.h, self.d, self.o = bone, m, x, y, z, w, h, d, o


def paint_box(tex, glow, b, u, v, seed):
    """Paint the box-UV net of one cube: bevelled faces in the material's ramp, its surface
    pattern, then the options (rim, band, gem, dots, emblem, stripes)."""
    w, h, d, m, o = b.w, b.h, b.d, b.m, b.o
    regions = {'top': (u + d, v, w, d), 'bottom': (u + d + w, v, w, d), 'right': (u, v + d, d, h),
               'front': (u + d, v + d, w, h), 'left': (u + d + w, v + d, d, h), 'back': (u + 2 * d + w, v + d, w, h)}

    def put(X, Y, c, emit):
        tex.putpixel((X, Y), c + (255,))
        glow.putpixel((X, Y), (c + (255,)) if emit else (0, 0, 0, 0))

    for f, (X, Y, A, C) in regions.items():
        if f in o.get('skip', ()): continue
        for i in range(A):
            for j in range(C):
                lvl = m.base + FACE_LVL[f]
                if f in SIDES:
                    if C >= 2: lvl += .8 if j == 0 else -.7 if j == C - 1 else 0
                    if A >= 3: lvl += .35 if i == 0 else -.35 if i == A - 1 else 0
                elif A >= 3 and C >= 3:
                    lvl += .4 if (i == 0 or j == 0) else -.4 if (i == A - 1 or j == C - 1) else 0
                r = pattern(m, f, i, j, A, C, seed + (2 if f in ('left', 'back') else 0))
                if r == CUT:
                    if not o.get('solid'): continue
                    r = (-.5, None)
                dl, col = r
                put(X + i, Y + j, rgb(col) if col else m.tone(lvl + dl), m.emit)
        rim, edge = o.get('rim'), o.get('edge', 'tblr')
        if rim and (f in SIDES or (f == 'top' and 't' in edge)):
            for i in range(A):
                for j in range(C):
                    on = ('t' in edge and j == 0) or ('b' in edge and j == C - 1) or \
                         ('l' in edge and i == 0) or ('r' in edge and i == A - 1)
                    if f == 'top': on = i in (0, A - 1) or j in (0, C - 1)
                    if f == 'bottom' or not on: continue
                    if tex.getpixel((X + i, Y + j))[3] == 0: continue
                    lv = rim.base + (.9 if j == 0 or i == 0 else -.5 if j == C - 1 else 0) + (.6 if (i + j) % 3 == 0 else 0)
                    put(X + i, Y + j, rim.tone(lv), rim.emit)
        for bm, row in o.get('bands', ()):
            if f in SIDES and 0 <= (row if row >= 0 else C + row) < C:
                jj = row if row >= 0 else C + row
                for i in range(A):
                    if tex.getpixel((X + i, Y + jj))[3]:
                        put(X + i, Y + jj, bm.tone(bm.base + (.8 if i == 0 else .4 if (i + jj) % 3 == 0 else 0)), bm.emit)
        for sm, col in o.get('stripes', ()):
            if f in ('front', 'back') and 0 <= (col if col >= 0 else A + col) < A:
                ii = col if col >= 0 else A + col
                for j in range(C):
                    if tex.getpixel((X + ii, Y + j))[3]:
                        put(X + ii, Y + j, sm.tone(sm.base + (.8 if j == 0 else 0) - (.3 if j % 3 == 2 else 0)), sm.emit)
        dots = o.get('dots')
        if dots and f in SIDES and A >= 3 and C >= 3:
            dm, step = dots
            for i in range(1, A - 1):
                for j in range(1, C - 1):
                    if (i - 1) % step == 0 and (j - 1) % step == 0 and (i + step <= A - 1 or i == 1):
                        put(X + i, Y + j, dm.tone(dm.base + 1.2), dm.emit)
        gem = o.get('gem')
        if gem and f in o.get('gemfaces', ('front',)):
            gm = gem
            gw, gh = (2, 2) if A >= 4 and C >= 4 else (1, 1) if A < 3 or C < 3 else (1, 1)
            gx, gy = (A - gw) // 2, (C - gh) // 2 if 'gemrow' not in o else o['gemrow']
            setting = o.get('setting')
            if setting and A >= gw + 2 and C >= gh + 2:
                for i in range(gx - 1, gx + gw + 1):
                    for j in range(gy - 1, gy + gh + 1):
                        put(X + i, Y + j, setting.tone(setting.base + (.8 if i < gx or j < gy else -.4)), setting.emit)
            for i in range(gw):
                for j in range(gh):
                    lv = gm.base + (1.6 if i == 0 and j == 0 else .4 if i == 0 or j == 0 else -.6)
                    put(X + gx + i, Y + gy + j, gm.tone(lv), gm.emit)
        emb = o.get('emblem')
        if emb and f in o.get('embfaces', ('front',)):
            em, rows = emb[0], emb[1]
            ex, ey = (A - len(rows[0])) // 2, (C - len(rows)) // 2 if len(emb) < 3 else emb[2]
            for j, row in enumerate(rows):
                for i, ch in enumerate(row):
                    if ch == '.': continue
                    lv = {'#': em.base + .4, '+': em.base + 1.6, 'O': em.base + 1.6, '*': em.base + 1.6, '-': em.base - 1, 'o': .5}[ch]
                    if 0 <= ex + i < A and 0 <= ey + j < C:
                        put(X + ex + i, Y + ey + j, em.tone(lv), em.emit)
    return regions


# ---------------------------------------------------------------- rig builder

# Vanilla armour shells of each bone (model space, relative to the bone pivot): x0, y0, z0, x1, y1, z1.
SHELL = {
    'head': [(-5, -9, -5, 5, 1, 5)],
    'body': [(-5, -1, -3, 5, 13, 3), (-4.5, -.5, -2.5, 4.5, 12.5, 2.5)],
    'right_arm': [(-4, -3, -3, 2, 11, 3)], 'left_arm': [(-2, -3, -3, 4, 11, 3)],
    'right_leg': [(-2.9, -.9, -2.9, 2.9, 12.9, 2.9), (-2.4, -.4, -2.4, 2.4, 12.4, 2.4)],
    'left_leg': [(-2.9, -.9, -2.9, 2.9, 12.9, 2.9), (-2.4, -.4, -2.4, 2.4, 12.4, 2.4)],
}
# Blockbench origin of each bone (export.py turns it into the PlayerModel part pivot).
ORIGIN = {'head': (0, 24, 0), 'body': (0, 24, 0), 'right_arm': (5, 22, 0), 'left_arm': (-5, 22, 0),
          'right_leg': (1.9, 12, 0), 'left_leg': (-1.9, 12, 0)}
MIRROR = {'right_arm': 'left_arm', 'right_leg': 'left_leg', 'head': 'head', 'body': 'body'}


class Piece:
    def __init__(self, name):
        self.name, self.boxes = name, []
        self.rng = random.Random(name)

    def uid(self): return str(uuid.UUID(int=self.rng.getrandbits(128), version=4))

    def box(self, bone, m, x, y, z, w, h, d, **o):
        """A cube with its minimum corner at (x, y, z) in the bone's model space."""
        assert bone in ORIGIN, bone
        assert all(isinstance(v, int) and v >= 1 for v in (w, h, d)), (self.name, bone, w, h, d)
        self.boxes.append(Box(bone, m, x, y, z, w, h, d, o))

    def c(self, bone, m, cx, cy, cz, w, h, d, **o):
        """A cube centred on (cx, cy, cz)."""
        self.box(bone, m, cx - w / 2, cy - h / 2, cz - d / 2, w, h, d, **o)

    def pair(self, bone, m, x, y, z, w, h, d, **o):
        """Authored on a right-hand bone (or the right half of head/body), mirrored to the left."""
        self.box(bone, m, x, y, z, w, h, d, **o)
        self.box(MIRROR[bone], m, -(x + w), y, z, w, h, d, **o)

    def cpair(self, bone, m, cx, cy, cz, w, h, d, **o):
        self.pair(bone, m, cx - w / 2, cy - h / 2, cz - d / 2, w, h, d, **o)

    # -- checks
    def lint(self):
        """Warn about faces coplanar with the vanilla shell (or another cube) facing the same way."""
        out = []
        for b in self.boxes:
            lo, hi = (b.x, b.y, b.z), (b.x + b.w, b.y + b.h, b.z + b.d)
            others = [(s[:3], s[3:], 'shell') for s in SHELL[b.bone]] + \
                     [((c.x, c.y, c.z), (c.x + c.w, c.y + c.h, c.z + c.d), 'cube %s %s' % (c.m.kind, (c.x, c.y, c.z, c.w, c.h, c.d)))
                      for c in self.boxes if c is not b and c.bone == b.bone]
            for ax in range(3):
                for side in (0, 1):
                    p = (lo, hi)[side][ax]
                    for olo, ohi, kind in others:
                        if abs((olo, ohi)[side][ax] - p) > .01: continue
                        o1, o2 = [k for k in range(3) if k != ax]
                        if min(hi[o1], ohi[o1]) - max(lo[o1], olo[o1]) > .01 and min(hi[o2], ohi[o2]) - max(lo[o2], olo[o2]) > .01:
                            out.append(f'{self.name}: {b.bone} {b.m.kind} {(b.x, b.y, b.z, b.w, b.h, b.d)} ~ {kind} on {"xyz"[ax]}={p}')
        return out

    # -- output
    def save(self):
        tex = Image.new('RGBA', (256, 256))
        glow = Image.new('RGBA', (256, 256))
        uvs, order = {}, []
        for b in self.boxes:
            b.key = (b.m.name, b.w, b.h, b.d, repr(sorted((k, repr(v)) for k, v in b.o.items())))
            if b.key not in uvs: uvs[b.key] = None; order.append(b)
        order.sort(key=lambda b: (-(b.h + b.d), -2 * (b.w + b.d)))
        x = y = rowh = 0
        for b in order:
            W, H = 2 * (b.w + b.d), b.h + b.d
            if x + W > 256: x, y, rowh = 0, y + rowh + 1, 0
            assert y + H <= 256, (self.name, 'texture full')
            uvs[b.key] = (x, y)
            paint_box(tex, glow, b, x, y, hsh(b.w, b.h, b.d) & 7)
            x += W + 1
            rowh = max(rowh, H)
        bones, outline, elements = {}, [], []
        for name in ORIGIN:
            if not any(b.bone == name for b in self.boxes): continue
            g = dict(name=name, uuid=self.uid(), origin=list(map(float, ORIGIN[name])), rotation=[0, 0, 0], color=0,
                     children=[], visibility=True, export=True, isOpen=True)
            bones[name] = g
            outline.append(g)
        for k, b in enumerate(self.boxes):
            ox, oy, oz = ORIGIN[b.bone]
            u, v = uvs[b.key]
            w, h, d = b.w, b.h, b.d
            frm = [ox - b.x - w, oy - b.y - h, oz + b.z]
            to = [ox - b.x, oy - b.y, oz + b.z + d]
            faces = {a: {'uv': c, 'texture': 0} for a, c in zip(
                ['north', 'east', 'south', 'west', 'up', 'down'],
                [[u + d, v + d, u + d + w, v + d + h], [u, v + d, u + d, v + d + h], [u + 2 * d + w, v + d, u + 2 * d + 2 * w, v + d + h],
                 [u + d + w, v + d, u + 2 * d + w, v + d + h], [u + d + w, v + d, u + d, v], [u + d + 2 * w, v, u + d + w, v + d]])}
            obj = dict(name=f'{b.bone}_{k}', type='cube', uuid=self.uid(), origin=list(map(float, ORIGIN[b.bone])), box_uv=True,
                       uv_offset=[u, v], faces=faces, rotation=[0, 0, 0], color=k % 8, **{'from': frm, 'to': to})
            bones[b.bone]['children'].append(obj['uuid'])
            elements.append(obj)
        # Dressing never animates a piece; the four clips check.py expects hold the rest pose.
        first = outline[0]
        anims = [dict(uuid=self.uid(), name=c, length=1, loop='loop', snapping=20, animators={first['uuid']: dict(
            name=first['name'], type='bone', keyframes=[dict(channel='rotation', uuid=self.uid(), time=0, interpolation='linear',
                                                            data_points=[dict(x='0', y='0', z='0')])])})
                 for c in ('idle', 'walk', 'strike', 'awaken')]
        buf = io.BytesIO()
        tex.save(buf, 'PNG')
        n = self.name
        obj = dict(meta=dict(format_version='4.10', model_format='free', box_uv=True), name=n,
                   resolution=dict(width=256, height=256), elements=elements, outliner=outline, animations=anims,
                   textures=[dict(name=n + '.png', id='0', uuid=self.uid(), width=256, height=256, uv_width=256, uv_height=256,
                                  relative_path=n + '.png', source='data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode(),
                                  internal=True)])
        (BB / (n + '.bbmodel')).write_text(json.dumps(obj))
        gp = ASSETS / 'textures/entity' / (n + '_glow.png')
        if glow.getbbox(): gp.parent.mkdir(parents=True, exist_ok=True); glow.save(gp)
        elif gp.exists(): gp.unlink()
        return len(elements), y + rowh


# ---------------------------------------------------------------- shape helpers


def art(p, bone, plane, at, rows, mats, depth=1, mirror=False, **o):
    """Pixel-art solids. rows are drawn as seen from the front (plane 'xy': columns run +x, so the
    player's right is on the left; rows run down), from the player's right side (plane 'zy':
    columns run front to back) or from above (plane 'xz': columns +x, rows front to back). Each
    character picks a material; runs of one character merge into rectangles. A material entry is a
    Mat or (Mat, offset along the third axis, depth, options). mirror repeats the drawing on the
    mirrored bone (x -> -x)."""
    rows = [r for r in rows.strip('\n').split('\n')]
    grid = {(i, j): ch for j, r in enumerate(rows) for i, ch in enumerate(r) if ch not in '. '}
    done = set()
    for (i, j), ch in sorted(grid.items(), key=lambda e: (e[0][1], e[0][0])):
        if (i, j) in done: continue
        w = 1
        while grid.get((i + w, j)) == ch and (i + w, j) not in done: w += 1
        h = 1
        while all(grid.get((i + a, j + h)) == ch and (i + a, j + h) not in done for a in range(w)): h += 1
        for a in range(w):
            for b in range(h): done.add((i + a, j + b))
        spec = mats[ch] if isinstance(mats[ch], tuple) else (mats[ch],)
        m, off, d, extra = spec[0], spec[1] if len(spec) > 1 else 0, spec[2] if len(spec) > 2 else depth, spec[3] if len(spec) > 3 else {}
        opts = dict(o, **extra)
        x0, y0, z0 = at
        if plane == 'xy': b = (x0 + i, y0 + j, z0 + off, w, h, d)
        elif plane == 'zy': b = (x0 + off, y0 + j, z0 + i, d, h, w)
        else: b = (x0 + i, y0 + off, z0 + j, w, d, h)
        p.box(bone, m, *b, **opts)
        if mirror: p.box(MIRROR[bone], m, -(b[0] + b[3]), *b[1:], **opts)


def sym(rows):
    """Mirror half-drawings (the player's right half, drawn as seen from the front) into full rows."""
    rows = [r for r in rows.strip('\n').split('\n')]
    n = max(len(r) for r in rows)
    return '\n'.join(r.ljust(n, '.') + r.ljust(n, '.')[::-1] for r in rows)


def M(kind, r, **k): return Mat(kind, r, **k)


class Pal:
    """The set's ramps at one tier, as tools/sprites.kit hands them to the icons and flat textures."""

    def __init__(self, s, t):
        (plate, cloth, trim, stone), _ = kit(s, t)
        self.s, self.t = s, t
        gem = GEHENA[LEAD[PACT_OF[s]]]
        self.plate = M('metal', plate)
        self.cloth = M('cloth', cloth)
        self.trim = M('gold' if t >= 2 else 'metal', trim)
        self.stone = M('gem', stone, emit=t >= 3)
        self.glow = M('glow', stone if t >= 3 else lift(gem, 2))
        self.gold = M('gold', 'gold' if t < 4 else 'parch')
        self.white = M('gold', 'parch', base=3.6)
        self.bone = M('bone', 'bone' if t < 4 else 'ivory')
        self.void = M('void', VOID)
        self.leather = M('leather', 'leather' if t else 'tan')
        self.fur = M('fur', 'fur')
        self.iron = M('metal', 'blackiron')
        self.chain = M('chain', 'iron')
        self.gemglow = M('glow', lift(gem, 2))
        self.coat = M('cloth', plate)
        self.rag = M('rag', cloth)
        self.wood = M('wood', 'wood')
        self.ice = M('ice', 'glass' if t < 3 else lift('veil', 1), emit=t >= 3)

    def rim(self, t0=2, m=None, edge='tb'):
        """Gilt edging from Ascendant up, on the top and bottom edges unless told otherwise."""
        return dict(rim=m or self.trim, edge=edge) if self.t >= t0 else {}


def pauldron(p, m, w=7, h=4, d=7, top=-4.5, out=-5.5, **o):
    """A plate over the right shoulder, mirrored to the left. The right arm shell spans x -4..2,
    y -3..11, z -3..3."""
    p.pair('right_arm', m, out, top, -d / 2, w, h, d, **o)


def collar(p, m, h=4, flare=0, **o):
    """Standing collar behind the head: a yoke over the upper back and a panel rising behind the
    helmet, the sides flaring out step by step."""
    p.box('body', m, -5.5, -1.5, 2.5, 11, 3, 4, **o)
    p.box('body', m, -5, -1.5 - h, 5.5, 10, h, 1, **o)
    for k in range(flare):
        p.pair('body', m, -6 - k, -1.5 - h + k, 4.5 - k, 1, h - k, 2, **o)


def belt(p, m, buckle=None, y=10, h=2, **o):
    p.box('body', m, -5.5, y, -3.5, 11, h, 7, **o)
    if buckle: p.box('body', buckle, -1.5, y - .5, -4.5, 3, h + 1, 1, gem=o.get('gem'), setting=None)


def cuff(p, m, y, h=2, r=7, **o):
    p.pair('right_leg', m, -r / 2, y, -r / 2, r, h, r, **o)


def toe(p, m, w=5, h=2, **o):
    p.pair('right_leg', m, -w / 2, 12 - h, -4, w, h, 1, **o)


def hood(p, m, brim=True, back=0, **o):
    """A cloth hood over the helmet that leaves the face open: crown, sides, back panel down to
    y=back and an overhanging front brim."""
    p.box('head', m, -5.5, -10, -5.5, 11, 1, 11, **o)
    p.pair('head', m, -6, -9, -5.5, 1, 8, 11, **o)
    p.box('head', m, -5, -9, 5, 10, 9 + back, 1, **o)
    if brim: p.box('head', m, -5.5, -9, -6.5, 11, 1, 1, **o)


def disc(r, inner=None, ch='#', inner_ch=None):
    """Rows of a filled disc (or a ring when inner is given) of radius r cells."""
    n = int(2 * r)
    rows = []
    for j in range(n):
        row = ''
        for i in range(n):
            d = math.hypot(i + .5 - r, j + .5 - r)
            row += ch if d <= r and (inner is None or d >= inner) else inner_ch if inner_ch and d < (inner or 0) else '.'
        rows.append(row)
    return '\n'.join(rows)


def crescent(r, dx, dy=0., ch='#'):
    """Rows of a crescent: a disc of radius r cells minus the same disc shifted by (dx, dy)."""
    n = int(2 * r)
    return '\n'.join(''.join(ch if math.hypot(i + .5 - r, j + .5 - r) <= r and math.hypot(i + .5 - r - dx, j + .5 - r - dy) > r
                               else '.' for i in range(n)) for j in range(n))


def halo(p, bone, m, r, cy, z, inner=None, cx=0, **o):
    """An upright ring behind the head (or back) centred on (cx, cy)."""
    n = int(2 * r)
    art(p, bone, 'xy', (cx - n / 2, cy - n / 2, z), disc(r, inner if inner is not None else r - 1), {'#': m}, **o)


def crown_ring(p, m, r, y, **o):
    """A floating ring seen from above, level with y."""
    n = int(2 * r)
    art(p, 'head', 'xz', (-n / 2, y, -n / 2), disc(r, r - 1), {'#': m}, **o)


def tails(p, m, n, lining=None, side=True, top=-1, **o):
    """Coat tails or a split skirt on the back (and outer side) of each leg."""
    p.pair('right_leg', m, -3, top, 3, 6, n, 1, **o)
    if side: p.pair('right_leg', lining or m, -4, top, -1.5, 1, n - 1, 4, **o)


# ---------------------------------------------------------------- the twelve bloodlines
# Each design takes the four pieces (helmet, chestplate, leggings, boots) and the palette; P.t is
# the tier: 0 Initiate, 1 Adept, 2 Ascendant, 3 Exalted, 4 Eternal.


def rows_of(a): return a.strip('\n').split('\n')


def tall(a): return len(rows_of(a))


def wide(a): return max(len(r) for r in rows_of(a))


def vesper(H, C, L, B, P):
    """House Vesper: court vampires. A sallet with a swept bat-ear crest and temple flares, the
    high collar, pointed pauldrons, frock-coat tails and cavalier boots. Eternal: bat wings, a
    spired white-gold crown and a halo of blood."""
    t = P.t
    plate, trim = P.plate, P.trim
    tip = P.glow if t >= 3 else trim
    # ---- helmet
    if t == 0:
        H.box('head', plate, -.5, -10, -5.5, 1, 1, 7)
    else:
        crest = ["""
.....##....
...######..
.#########.""", """
......##...
....####...
..#######..
#########..""", """
.......*...
......##...
....#####..
..#######..
#########.."""][min(t, 3) - 1]
        art(H, 'head', 'zy', (-.5, -9 - tall(crest), -5.5), crest, {'#': (plate, 0, 1, P.rim(edge='t')), '*': tip})
        flare = ["""
.....##
...####
.####..
##.....""", """
......##
....####
..####..
####....
#.......""", """
.......*
......##
.....##.
....###.
..####..
####....
#.......""", """
........*
.......**
......##.
.....###.
...####..
.####....
##......."""][t - 1]
        art(H, 'head', 'zy', (-6, -4 - tall(flare), -3.5), flare, {'#': (plate, 0, 1, P.rim(edge='t')), '*': tip}, mirror=True)
    if t >= 2:   # a gem on the brow in a gilt setting
        H.box('head', trim, -1.5, -8.5, -6, 3, 3, 1, gem=P.stone)
    if t >= 4:   # spired white-gold crown and a halo of blood
        art(H, 'head', 'xy', (-5.5, -14, -6.5), """
*....*....*
#...###...#
##.#####.##
###########""", {'#': P.white, '*': P.glow})
        halo(H, 'head', P.glow, 7.5, -8, 6.5)
    # ---- chestplate
    if t == 0:
        collar(C, plate, h=2)
    else:
        collar(C, plate, h=4 + t, flare=1 + min(t, 3), **P.rim(edge='t'))
        if t >= 3:
            art(C, 'body', 'xy', (-5, -6.5 - t - 3, 5.5), sym("""
*....
#..*.
##.#."""), {'#': trim, '*': P.glow})
        pauldron(C, plate, **P.rim(edge='b'))
        steps = [(-6.5, -5.5, 3, 5), (-7.5, -6.5, 2, 3), (-8.5, -7.5, 1, 1)] + ([(-9.5, -8.5, 1, 1)] if t >= 3 else [])
        for k, (x, y, w, d) in enumerate(steps):
            C.pair('right_arm', tip if k == len(steps) - 1 and t >= 3 else plate, x, y, -d / 2, w, 1, d)
        if t >= 2:
            pauldron(C, plate, w=6, h=2, d=7, top=-.5, out=-6, **P.rim(edge='b'))
            C.box('body', trim, -1.5, .5, -4, 3, 3, 1, gem=P.stone)
        if t >= 3:
            C.pair('body', P.chain, -4.5, 3.5, -3.5, 3, 1, 1)
    if t >= 4:   # bat wings on a mount over the spine
        wing = sym("""
B................
BB...............
.BB..............
.BBB.............
.mBBB............
.mmmBBB..........
.mmmmmBBB........
..mmmmmmBBB......
..mmmmmmmmBBB....
..mBmmmmmmmmBBBb.
..mBmmmmBmmmmmmb.
...mBmmmBmmmmmmb.
...mBmmmmBmmmmmb.
...mmBmmmBmmmm...
....mBmmmmBmmm...
....m.Bmmm.Bmm...
......Bmm...Bm...
.......m.....m...""")
        art(C, 'body', 'xy', (-17, -12, 7), wing, {'B': (P.white, 0, 1), 'm': (M('membrane', 'blood'), .5, 1),
                                                    'b': (P.plate, -4, 5)})
    # ---- leggings
    belt(L, P.leather if t < 2 else plate, buckle=trim, **({'gem': P.stone} if t >= 2 else {}))
    if t >= 1:
        n = {1: 9, 2: 10, 3: 11, 4: 13}[t]
        hem = dict(bands=[(P.white if t >= 4 else trim, -1)]) if t >= 2 else {}
        tails(L, P.coat, n, lining=P.void if t >= 4 else P.cloth, **hem)
        if t >= 3:
            L.pair('right_leg', plate, -2.5, -1, -4, 5, 4, 1, gem=P.stone, **P.rim(edge='b'))
    # ---- boots
    if t == 0:
        cuff(B, plate, 5.5)
    else:
        cuff(B, plate, 5, h=2, r=8, **P.rim(edge='t'))
        B.pair('right_leg', plate, -1, 11, -5, 2, 1, 1)
        if t >= 2:
            B.pair('right_leg', trim, -.5, 10, 3.5, 1, 1, 2)
            B.pair('right_leg', trim, -2.5, 8, -3.5, 5, 1, 1, gem=P.stone)
        if t >= 3:
            B.pair('right_leg', tip, -.5, 2, -5, 1, 3, 1)
        if t >= 4:
            art(B, 'right_leg', 'zy', (-5, 6, 0), """
...##
.####
###..""", {'#': P.white}, mirror=True)


def strigoi(H, C, L, B, P):
    """Strigoi Brood: feral grave vampires. A tattered burial hood with bat ears, a rib cage of
    bone, one skull pauldron and one rag sleeve, loin rags and taloned feet. Eternal: skeletal
    wings and a crown of grave-fire."""
    t = P.t
    bone, rag, trim = P.bone, P.rag, P.trim
    tip = P.glow if t >= 3 else bone
    inner = M('membrane', 'rose' if t < 3 else 'venom')
    # ---- helmet
    if t == 0:
        H.box('head', P.cloth, -1, -10, 1, 2, 1, 4)
    else:
        hood(H, rag, back=1)
    if t == 1:
        art(H, 'head', 'zy', (-1, -12, 0), """
....##
..####""", {'#': (P.cloth, 0, 2)})
    if t >= 1:
        ears = ["""
#.........#
#i.......i#
##i.....i##""", """
#.........#
#i.......i#
#ii.....ii#
##i.....i##""", """
*.........*
#i.......i#
#ii.....ii#
##i.....i##
.##.....##."""][min(t, 3) - 1]
        art(H, 'head', 'xy', (-5.5, -10 - tall(ears), -1), ears, {'#': (P.cloth, 0, 2), 'i': (inner, .5, 1), '*': tip})
    if t >= 2:   # a ridge of vertebrae over the crown
        art(H, 'head', 'zy', (-1, -12, -4), """
.#.#.#.#.
#########""", {'#': (bone, 0, 2, P.rim(edge='t'))})
    if t >= 3:   # fangs under the brim and a venom gem on the brow
        art(H, 'head', 'xy', (-4.5, -8, -7), """
#.#.....#.#
#.........#""", {'#': bone})
        H.box('head', P.glow, -1, -10.5, -7.5, 2, 2, 1)
    if t >= 4:
        art(H, 'head', 'zy', (-7, -16, -3), """
.....*
....##
...##.
..##..
.##...
##....""", {'#': bone, '*': P.glow}, mirror=True)
        crown_ring(H, P.glow, 6, -16)
    # ---- chestplate
    if t == 0:
        C.box('body', bone, -1, 1, -4, 2, 3, 1)
    else:
        deep = 2 if t >= 2 else 1
        for y in (2, 4, 6) + ((8,) if t >= 2 else ()):
            C.pair('body', bone, -4.5, y, -3 - deep, 4, 1, deep)
        C.box('body', bone, -.5, 1, -4 - deep, 1, 8, 1)
        C.box('right_arm', bone, -5.5, -5, -3.5, 7, 5, 7, emblem=(M('metal', 'charcoal'), ['#.#', '...']), embfaces=('right', 'front'),
              **P.rim(edge='b'))
        C.box('left_arm', rag, -2.5, -4, -3.5, 7, 9, 7)
        C.box('body', rag, -5.5, -1.5, 3.5, 11, 9 + t, 1)
        if t >= 2:
            for y in range(0 if t < 4 else 2, 10, 2): C.box('body', bone, -1, y, 4.5, 2, 1, 1)
        if t >= 3:
            art(C, 'right_arm', 'xy', (-5.5, -9, -.5), """
*..*...
#..#.*.
#..#.#.
##.#.#.""", {'#': bone, '*': tip})
            C.box('body', P.glow, -1, 3, -7, 2, 2, 1)
    if t >= 4:
        wing = sym("""
B..............
.B.............
.BB............
..BB...........
.r.BB..........
.rr.BBB........
.rrr..BBB......
..rrBrrrBBBB...
..rrBrrrrrrBBBb
...rBrrrBrrrrrb
...r.BrrBrrrr..
.....BrrrBrr...
......r..Brr...
.........r.....""")
        art(C, 'body', 'xy', (-15, -9, 6), wing, {'B': (bone, 0, 1), 'r': (M('rag', 'shroud'), .5, 1), 'b': (bone, -2, 3)})
        C.box('body', P.glow, -.5, 1, 5, 1, 1, 1)
    # ---- leggings
    belt(L, M('rope', 'shroud'), h=1, y=10.5)
    if t >= 1:
        L.pair('right_leg', rag, -2.5, -1, -4, 5, 7 + t, 1)
        L.pair('right_leg', rag, -2.5, -1, 3, 5, 8 + t, 1)
        L.pair('right_leg', bone, -1.5, 4, -5, 3, 2, 1, **P.rim(edge='t'))
    if t >= 2:
        for z in (-2, 1): L.pair('right_leg', bone, -4, -1, z, 1, 3 + (z > 0), 1)
    if t >= 3:
        L.box('body', bone, -2, 9, -5, 4, 4, 1, emblem=(P.glow, ['#..#', '....', '.##.']))
    if t >= 4:
        L.pair('right_leg', rag, -3.5, -.5, -1.5, 1, 11, 5)
    # ---- boots
    cuff(B, M('rope', 'shroud') if t == 0 else rag, 6 if t == 0 else 5, h=1 if t == 0 else 2)
    if t >= 1:
        n = 2 if t < 4 else 3
        for x in (-2.5, -.5, 1.5): B.pair('right_leg', bone, x, 11, -3.5 - n, 1, 1, n)
    if t >= 2: cuff(B, P.trim, 8, h=1, r=7)
    if t >= 3: B.pair('right_leg', tip, -.5, 9, 3.5, 1, 2, 2)
    if t >= 4:
        art(B, 'right_leg', 'zy', (-4.5, 2, -1), """
#...
##..
.##.
..##""", {'#': bone}, mirror=True)


def lilin(H, C, L, B, P):
    """Lilin Coven: witches of the blood. A silver circlet with a standing crescent and a veil,
    bell sleeves, a split robe and curled slippers. Exalted grows curling horns; Eternal floats a
    crescent halo and spreads moth wings with glowing eyes."""
    t = P.t
    trim, cloth = P.trim, P.cloth
    tip = P.glow if t >= 3 else trim
    # ---- helmet
    H.c('head', trim if t else P.plate, 0, -6.5, 0, 11, 1, 11, **({'gem': P.stone} if t == 0 else {}))
    if t >= 1:
        moon = ["""
#...#
##.##
.###.""", """
#.....#
#..*..#
##.#.##
.##.##.
..###..""", """
*.....*
#..*..#
#..#..#
##.#.##
.##.##.
..###.."""][min(t, 3) - 1] if t < 4 else """
#...*...#
#...#...#
##..#..##
.##.#.##.
..##*##..
...###..."""
        art(H, 'head', 'xy', (-wide(moon) / 2, -7 - tall(moon), -6.5), moon, {'#': trim, '*': P.stone if t < 3 else P.glow})
        H.box('head', cloth, -4.5, -7, 5.5, 9, {1: 10, 2: 11, 3: 12, 4: 14}[t], 1, **(dict(bands=[(tip, -1)]) if t >= 2 else {}))
    if t >= 3:
        art(H, 'head', 'zy', (-6.5, -15, -2), """
.*....
.##...
..##..
...#..
..##..
.##...
##....
#.....""", {'#': P.plate, '*': P.glow}, mirror=True)
    if t >= 4:
        crown_ring(H, P.glow, 7, -16)
    # ---- chestplate
    if t == 0:
        C.box('body', trim, -1, 1, -4, 2, 2, 1, gem=P.stone)
    else:
        collar(C, cloth, h=3, flare=1, **P.rim(edge='t'))
        sleeve = M('rag', cloth.ramp) if t >= 3 else cloth
        C.pair('right_arm', sleeve, -4.5, 4, -3.5, 7, 8 + (t >= 3), 7, **(dict(bands=[(tip, -1)]) if t >= 2 else {}))
        if t >= 2:
            pauldron(C, trim, w=6, h=2, d=7, top=-3.5, out=-5)
            C.box('body', trim, -1.5, 1, -4, 3, 3, 1, emblem=(P.stone, ['.#.', '#+#', '.#.']))
        if t >= 3:
            art(C, 'right_arm', 'xy', (-5, -7.5, -.5), """
.*
##
#.""", {'#': P.plate, '*': P.glow}, mirror=True)
    if t >= 4:
        wing = sym("""
....FFF.......
..FFmmmFF.....
.FmmmmmmmF....
FmmmoommmmF...
FmmooOOmmmmF..
FmmoOOommmmmF.
.FmmoommmmmmFF
..FFmmmmmmmFFb
....FFmmmFFF.b
....FmmmmF...b
...FmmommmF...
...FmmmmmmF...
....FFmmmF....
......FFF.....""")
        art(C, 'body', 'xy', (-14, -9, 7), wing, {'F': (P.white, 0, 1), 'm': (M('membrane', 'violet'), .5, 1), 'o': (P.glow, 0, 1),
                                                   'O': (M('glow', 'parch'), 0, 1), 'b': (P.plate, -3, 4)})
    # ---- leggings
    belt(L, cloth, buckle=trim, h=1, y=10.5)
    if t >= 1:
        n = {1: 9, 2: 10, 3: 11, 4: 13}[t]
        hem = dict(bands=[(tip, -1)]) if t >= 2 else {}
        L.pair('right_leg', cloth, -3, -1, -4, 6, n - 1, 1, **hem)
        tails(L, cloth, n, lining=P.void if t >= 4 else cloth, **hem)
    if t >= 2:
        for x in (-4, 3): L.box('body', P.chain, x, 11, -4, 1, 3, 1)
        for x in (-4, 3): L.box('body', P.stone, x, 14, -4, 1, 1, 1)
    # ---- boots
    cuff(B, cloth if t else P.plate, 6, h=1)
    if t >= 1:
        B.pair('right_leg', cloth, -1, 11, -5, 2, 1, 1)
        B.pair('right_leg', trim, -.5, 10, -6, 1, 1, 1)
    if t >= 2: cuff(B, P.gold, 8, h=1, r=7, gem=P.stone)
    if t >= 4:
        art(B, 'right_leg', 'zy', (-4.5, 6, 0), """
..FF
.FmF
FmF.""", {'F': P.white, 'm': P.glow}, mirror=True)


def draugr(H, C, L, B, P):
    """Draugr Host: barrow-risen vampire warlords. A great helm with a raised cross brace and
    cheek guards, heavy spiked pauldrons over a mail gorget, a round shield, mail skirt and
    sabatons. Exalted horns and ember eyes; Eternal carries a war banner and a jagged crown."""
    t = P.t
    plate, trim = P.plate, P.trim
    tip = P.glow if t >= 3 else trim
    # ---- helmet
    if t == 0:
        H.box('head', plate, -.5, -8, -6, 1, 5, 1)
    else:
        H.c('head', plate, 0, -9, 0, 12, 1, 12, **P.rim(edge='tb'))
        H.pair('head', plate, -6, -6, -5.5, 1, 7, 6, **P.rim(edge='b'))
        art(H, 'head', 'xy', (-4.5, -8.5, -6), """
....#....
....#....
....#....
....#....
#########
....#....
....#....
....#....""", {'#': plate})
    if t == 2:
        art(H, 'head', 'zy', (-7, -10, -1), """
.#
##""", {'#': trim}, mirror=True)
    if t >= 3:
        horn = """
*......
#......
##.....
.##....
..###..
....###""" if t == 3 else """
*........
#........
##.......
.#.......
.##......
..###....
....#####"""
        art(H, 'head', 'xy', (-5 - wide(horn), -6 - tall(horn), -1), horn, {'#': (P.bone if t < 4 else P.white, 0, 2), '*': P.glow},
            mirror=True)
        H.pair('head', P.glow, -3.5, -5, -7, 2, 1, 1)
    if t >= 4:
        art(H, 'head', 'xy', (-6, -13, -6.5), """
#..#..#..#..
#.##.##.##.#
############""", {'#': P.iron})
    # ---- chestplate
    if t == 0:
        C.box('body', P.chain, -6, -1.5, -4, 12, 4, 8)
    else:
        C.box('body', P.chain, -6, -1.5, -4, 12, 4, 8)
        pauldron(C, plate, w=8, h=4, d=8, top=-4.5, out=-6.5, **P.rim(edge='b'))
        pauldron(C, plate, w=7, h=2, d=7, top=-.5, out=-6, **P.rim(edge='b'))
        spikes = ["""
#.....
#...#.
##..#.""", """
#.....
#...#.
#...#.
##.##.""", """
*.....
#...*.
#...#.
##..#.
##.##.""", """
*.....
#..*..
#..#..
##.#..
##.##.
##.##."""][t - 1]
        art(C, 'right_arm', 'xy', (-6, -4.5 - tall(spikes), -.5), spikes, {'#': (P.iron if t < 4 else P.white, 0, 1), '*': tip},
            mirror=True)
        if t >= 3:
            C.pair('right_arm', P.chain, -7, -.5, -3.5, 1, 4, 1)
    if t >= 2:
        art(C, 'body', 'xy', (-5, 0, 3.5), disc(5), {'#': P.wood})
        halo(C, 'body', P.iron, 5, 5, 4.5)
        C.box('body', P.trim, -1, 4, 5, 2, 2, 1)
    if t >= 4:
        C.box('body', P.wood, -7, -17, 3.5, 1, 27, 1)
        C.box('body', P.white, -14, -18, 3.5, 8, 1, 1)
        C.box('body', P.white, -7.5, -20, 3, 2, 2, 2)
        C.box('body', M('rag', 'blood'), -14, -17, 4, 7, 15, 1, emblem=(P.glow, ['..#..', '.###.', '#.#.#', '..#..', '..#..'], 3),
              embfaces=('front', 'back'))
    # ---- leggings
    belt(L, P.leather if t < 2 else plate, buckle=trim)
    if t >= 1:
        L.pair('right_leg', P.chain, -3.5, -1, -3.5, 7, 5, 7)
        L.box('body', P.cloth, -2, 12.5, -4.5, 4, 3 + 2 * t, 1, **(dict(rim=trim, edge='lr') if t >= 2 else {}),
              **({'emblem': (P.glow if t >= 3 else trim, ['.#.', '###', '.#.'], 3)} if t >= 2 else {}))
    if t >= 2:
        L.pair('right_leg', plate, -4.5, -1.5, -3, 1, 5, 6, **P.rim(edge='b'))
    if t >= 3:
        L.pair('right_leg', tip, -5.5, 0, -.5, 1, 1, 1)
    # ---- boots
    cuff(B, plate, 6, h=1, r=7)
    if t >= 1:
        toe(B, plate, w=5, h=2, **P.rim(edge='t'))
    if t >= 3:
        B.pair('right_leg', plate, -2, 1, -4, 4, 4, 1, **P.rim(edge='b'))
        B.pair('right_leg', tip, -.5, 2, -6, 1, 1, 2)
        if t >= 4: B.pair('right_leg', P.white, -.5, 0, -5, 1, 1, 1)


def frost(H, C, L, B, P):
    """Frostfang: werewolves of the glaciers. A wolf pelt worn as a hood (snout over the brow,
    ears, fangs), a fur mantle over steel, a fur kilt and fur-topped boots with claws. Exalted
    grows a crown of glowing ice; Eternal a halo of shards and wings of ice."""
    t = P.t
    fur = M('fur', 'fur' if t < 3 else 'snow')
    plate, trim, bone = P.plate, P.trim, P.bone
    ice = M('ice', 'glass' if t < 3 else lift('veil', 1), emit=t >= 3)
    inner = M('membrane', 'rose')
    # ---- helmet
    if t == 0:
        art(H, 'head', 'xy', (-5, -11, -1), """
#........#
##......##""", {'#': (fur, 0, 2)})
    else:
        H.box('head', fur, -5.5, -10, -5.5, 11, 1, 11)
        H.box('head', fur, -5, -9, 5, 10, 10 + t, 1)
        H.box('head', fur, -2.5, -9.5, -9.5, 5, 3, 4, **P.rim(edge='b'))
        H.box('head', P.iron, -1, -10, -10, 2, 1, 1)
        H.pair('head', M('glow', 'moon' if t < 3 else lift('veil', 2)), -3.5, -9.5, -6, 1, 1, 1)
        art(H, 'head', 'xy', (-2, -6.5, -9), "#..#" if t < 2 else "####\n#..#", {'#': bone})
        ears = """
#.........#
##.......##
#i#.....#i#""" if t < 2 else """
#.........#
##.......##
#i#.....#i#
#ii#...#ii#"""
        art(H, 'head', 'xy', (-5.5, -10 - tall(ears), 0), ears, {'#': (fur, 0, 2), 'i': (inner, -.5, 1)})
    if t >= 3:
        crown = """
...*...
.*.#.*.
.#.#.#.
##.#.##""" if t == 3 else """
.....*.....
..*..#..*..
..#.*#*.#..
*.#.###.#.*
#.#.###.#.#
###########"""
        art(H, 'head', 'xy', (-wide(crown) / 2, -10 - tall(crown), -3), crown, {'#': ice, '*': M('glow', ice.ramp)})
    if t >= 4:
        art(H, 'head', 'xy', (-8, -17, 6.5), """
.......#........
...#...#...#....
....#..#..#.....
.#...#####...#..
..#.##...##.#...
...#.......#....
####.......####.
...#.......#....
..#.........#...
.#...........#..""", {'#': M('glow', ice.ramp)})
    # ---- chestplate
    if t == 0:
        collar(C, fur, h=2)
    else:
        collar(C, fur, h=3, flare=1)
        pauldron(C, fur, w=8, h=4, d=8, top=-4.5, out=-6.5)
        art(C, 'body', 'xy', (-3.5, 1, -4), "#.#.#.#" if t < 2 else "#.#.#.#\n..#.#..", {'#': bone})
        if t >= 2:
            pauldron(C, plate, w=7, h=2, d=7, top=-.5, out=-6, **P.rim(edge='b'))
            C.box('body', trim, -1, .5, -4.5, 2, 2, 1, gem=P.stone)
        if t >= 3:
            art(C, 'right_arm', 'xy', (-7, -9, -.5), """
.#....
.#..#.
##.##.
##.#..""" if t == 3 else """
.#.....
.#...#.
##..##.
##.##..
##.#...""", {'#': ice}, mirror=True)
    if t >= 4:
        shards = sym("""
#.............
.#......#.....
.##.....#.....
..##....##....
...##...##..#.
....##..##.##.
.....###.###..
......#######b
........#####b""")
        art(C, 'body', 'xy', (-14, -10, 7), shards, {'#': (M('glow', ice.ramp), 0, 1), 'b': (plate, -3, 4)})
    # ---- leggings
    belt(L, P.leather, buckle=trim if t >= 1 else None)
    if t >= 1:
        L.pair('right_leg', fur, -3.5, -1, -3.5, 7, 5 + (t >= 4) * 3, 7)
    if t >= 2:
        L.pair('right_leg', plate, -2.5, 3.5, -4.5, 5, 2, 1, **P.rim(edge='b'))
    if t >= 3:
        for x in (-4, -1, 2): L.box('body', ice, x + .5, 12.5, -4.5, 1, 3 if x != -1 else 4, 1)
    # ---- boots
    if t == 0:
        cuff(B, fur, 6, h=2)
    else:
        cuff(B, fur, 4, h=3, r=8)
        for x in (-2.5, -.5, 1.5): B.pair('right_leg', bone, x, 11, -5, 1, 1, 2)
        if t >= 2:
            B.pair('right_leg', plate, -2, 7, -4, 4, 3, 1, **P.rim(edge='b'))
        if t >= 3:
            B.pair('right_leg', ice, -.5, 8, 3.5, 1, 3, 2)
            B.pair('right_leg', ice, -.5, 2, -5, 1, 2, 1)


def moonhowl(H, C, L, B, P):
    """Moonhowl Pack: night-blue cloaks and silver crescents. A hood with wolf ears and a standing
    moon sigil, a hooded mantle with crescent pauldrons, tassets hung with moon charms and
    clawed boots. Eternal: a full moon behind the head and a great crescent on the back."""
    t = P.t
    cloth, plate, trim = P.cloth, P.plate, P.trim
    moon = P.glow if t >= 3 else trim
    pale = M('glow', 'glass' if t < 3 else lift('veil', 2))
    cres = """
.##.
#...
#...
.##."""
    # ---- helmet
    if t == 0:
        art(H, 'head', 'xy', (-2, -10, -6), """
#..#
.##.""", {'#': P.trim})
    else:
        hood(H, cloth, **P.rim(edge='b'))
        ears = """
#.........#
##.......##
###.....###""" if t < 3 else """
#.........#
##.......##
###.....###
###.....###"""
        art(H, 'head', 'xy', (-5.5, -10 - tall(ears), 0), ears, {'#': (plate, 0, 2)})
        big = cres if t == 1 else """
..###.
.#....
#.....
#..*..
#.....
.#....
..###."""
        art(H, 'head', 'xy', (-wide(big) / 2, -9 - tall(big), -6.5), big, {'#': moon, '*': P.stone})
    if t >= 3:
        for x in (-6.5, 5.5): H.box('head', pale, x, -6, -3, 1, 1, 1)
    if t >= 4:
        halo(H, 'head', pale, 8, -6, 7, inner=0)
        halo(H, 'head', P.white, 8.5, -6, 6.5)
    # ---- chestplate
    if t == 0:
        C.box('body', trim, -1, 1, -4, 2, 2, 1)
    else:
        C.box('body', cloth, -5.5, -1.5, 3.5, 11, 6 + 2 * t, 1, **P.rim(edge='b'))
        pauldron(C, cloth, w=7, h=3, d=7, top=-4, **P.rim(edge='b'))
        pauldron(C, plate, w=6, h=3, d=8, top=-1, out=-6, emblem=(moon, rows_of(cres)), embfaces=('right', 'left'))
        art(C, 'body', 'xy', (-1.5, 1, -4), """
.#.
#..
#..
.#.""" if t < 2 else """
..#.
.#..
#.*.
#...
.#..
..#.""", {'#': moon, '*': P.stone})
        if t >= 3:
            for x, y in ((-4, 6), (3, 3), (-3, 9)): C.box('body', pale, x, y, -4, 1, 1, 1)
    if t >= 4:
        art(C, 'body', 'xy', (-11, -12, 7), crescent(11, 5.5, -2.5), {'#': (M('glow', lift('veil', 2)), 0, 1)})
        for x, y in ((6, -10), (9, -4), (4, -14), (-9, -13)): C.box('body', pale, x, y, 7, 1, 1, 1)
        C.box('body', plate, -2, 1, 4.5, 4, 4, 3)
    # ---- leggings
    belt(L, P.leather if t < 2 else cloth, buckle=trim)
    if t >= 1:
        L.pair('right_leg', plate, -4, -1, -2.5, 1, 6, 5, **P.rim(edge='b'))
        art(L, 'body', 'xy', (-1.5, 12.5, -4.5), """
.#.
#..
.#.""", {'#': moon})
    if t >= 2:
        tails(L, cloth, 7 + 2 * t, side=False, bands=[(moon, -1)])
    if t >= 4:
        for x, y in ((-2, 2), (1, 5), (-1, 8)): L.pair('right_leg', pale, x, y, 4, 1, 1, 1)
    # ---- boots
    cuff(B, plate if t == 0 else cloth, 6, h=1)
    if t >= 1:
        B.pair('right_leg', plate, -2, 1, -4, 4, 3, 1, emblem=(moon, ['#..', '.##']) if t >= 2 else None)
        for x in (-2.5, 1.5): B.pair('right_leg', P.bone, x, 11, -5, 1, 1, 2)
    if t >= 3:
        B.pair('right_leg', moon, -.5, 0, -5, 1, 1, 1)


def bloodmaw(H, C, L, B, P):
    """Bloodmaw Ravagers: the butcher pack. A horned skull helm with a toothed jaw, crossed
    chains, rust pauldrons bristling with bone spikes, a pelt kilt and spiked knees. Exalted adds
    a mohawk of spikes and burning eyes; Eternal a spine of great bone spines and a halo of
    blood."""
    t = P.t
    plate, bone, trim = P.plate, P.bone, P.trim
    tip = P.glow if t >= 3 else bone
    hide = M('fur', 'tan')
    chain = M('chain', 'iron' if t < 2 else 'gold' if t < 4 else 'parch')
    # ---- helmet
    if t == 0:
        art(H, 'head', 'zy', (-6, -9, -1), "#\n#", {'#': bone}, mirror=True)
    else:
        horn = ["""
#.....
#.....
##....
.###..
...###""", """
#......
#......
##.....
.##....
..###..
....###""", """
*.......
#.......
##......
.##.....
..##....
...###..
.....###""", """
*.........
##........
.##.......
..##......
..###.....
...####...
.....#####"""][t - 1]
        art(H, 'head', 'xy', (-5 - wide(horn), -5 - tall(horn), -2), horn, {'#': (bone, 0, 2), '*': tip}, mirror=True)
        art(H, 'head', 'xy', (-4.5, -1, -6), """
#.#.#.#.#
#########""", {'#': bone})
    if t >= 2:
        H.box('head', trim, -1.5, -10, -6, 3, 2, 1, gem=P.stone)
    if t >= 3:
        art(H, 'head', 'zy', (-.5, -12, -4), """
#..#..#..
#.##.##.#
#########""", {'#': (bone, 0, 1)})
        H.pair('head', P.glow, -3.5, -5, -6, 2, 1, 1)
    if t >= 4:
        halo(H, 'head', P.glow, 7.5, -7, 6.5)
    # ---- chestplate
    if t == 0:
        art(C, 'body', 'xy', (-4, 0, -4), """
##......
.##.....
..##....
...##...
....##..
.....##.""", {'#': chain})
    else:
        art(C, 'body', 'xy', (-4, 0, -4), """
##....##
.##..##.
..####..
..####..
.##..##.
##....##""", {'#': chain})
        pauldron(C, plate, w=7, h=4, d=7, **P.rim(edge='b'))
        spikes = ["""
#...#.
#...#.""", """
#..#..#
#..#..#
##.##.#""", """
*..*..*
#..#..#
#..#..#
##.##.#""", """
*..*..*
#..#..#
#..#..#
##.##.#
##.##.#"""][t - 1]
        art(C, 'right_arm', 'xy', (-5.5, -4.5 - tall(spikes), -.5), spikes, {'#': bone, '*': tip}, mirror=True)
    if t >= 2:
        C.box('left_arm', bone, 1, -1, -4, 4, 4, 8, emblem=(M('metal', 'charcoal'), ['#.#', '...', '.#.']), embfaces=('left', 'front'))
    if t >= 4:
        art(C, 'body', 'zy', (-.5, -6, 3), """
...##..
..###..
.####..
.###...
.####..
..####.
.####..
.###...
.####..
..##...
.##....
.#.....""", {'#': (bone, 0, 1)})
        art(C, 'body', 'zy', (-2.5, -2, 3), """
..##.
.###.
.###.
..##.
.###.
..##.""", {'#': (bone, 0, 1)}, mirror=True)
    # ---- leggings
    belt(L, P.leather, buckle=bone if t < 2 else trim, **({'gem': P.stone} if t >= 2 else {}))
    if t >= 1:
        L.pair('right_leg', hide, -3.5, -1, -3.5, 7, 5 + (t >= 4) * 2, 7)
        L.box('body', chain, -5, 12, -4.5, 3, 1, 1)
    if t >= 2:
        L.box('body', bone, -2, 9, -5.5, 4, 4, 1, emblem=(P.glow if t >= 3 else M('metal', 'charcoal'), ['#..#', '....', '.##.']))
    if t >= 3:
        L.pair('right_leg', tip, -5.5, 1, -.5, 2, 1, 1)
    # ---- boots
    cuff(B, chain if t == 0 else P.leather, 6, h=1)
    if t >= 1:
        B.pair('right_leg', plate, -2, 1, -4, 4, 4, 1, **P.rim(edge='b'))
        B.pair('right_leg', bone, -.5, 2, -6, 1, 1, 2)
        cuff(B, chain, 8, h=1, r=7)
    if t >= 3:
        B.pair('right_leg', tip, -.5, 1, -7, 1, 1, 1)
        B.pair('right_leg', bone, -4, 9, -.5, 1, 1, 1)


def thornhide(H, C, L, B, P):
    """Thornhide Circle: druids of root and antler. Antlers over a bark brow, bark slabs on the
    shoulders tufted with moss, a leaf kilt and boots that root into the ground. Exalted antlers
    bud with venom light; Eternal crowns them in bloom, adds a thorn halo and branches on the
    back."""
    t = P.t
    bark, moss, bone = M('wood', 'bark'), M('leaf', 'moss'), P.bone
    horn = M('bone', 'bone' if t < 2 else 'gold' if t < 4 else 'ivory')
    bud = P.glow if t >= 3 else M('leaf', 'venom')
    # ---- helmet
    if t == 0:
        art(H, 'head', 'xy', (-4, -11, -.5), """
#......#
##....##""", {'#': P.wood})
    else:
        antler = ["""
#..#...
.#.#...
..##.#.
...###.
....##.""", """
#...#....
#..#..#..
.#.#..#..
..##.#...
...###...
....###..
.....##..""", """
*...*....
#..#..*..
#..#..#..
.#.#..#..
..##.#...
...###...
....###..
.....##..""", """
*..*...*....
#..#..*#....
#..#..#..*..
.#.#..#..#..
.#.#..#.#...
..##.#..#...
...###.#....
....####....
.....###....
......##...."""][t - 1]
        art(H, 'head', 'xy', (-4 - wide(antler) + 2, -9 - tall(antler), -.5), antler, {'#': horn, '*': bud}, mirror=True)
        H.box('head', bark, -5.5, -8.5, -6, 11, 2, 1, **P.rim(edge='b'))
    if t >= 2:
        art(H, 'head', 'xy', (-5.5, -10.5, -1.5), "##.......##", {'#': (moss, 0, 3)})
    if t >= 4:
        halo(H, 'head', M('wood', 'bark'), 8, -8, 6.5)
        for x, y in ((-7, -11), (5, -13), (-2, -16), (6, -6), (-8, -5)): H.box('head', P.glow, x, y, 5.5, 1, 1, 1)
    # ---- chestplate
    if t == 0:
        C.box('body', bark, -3, 1, -4, 6, 4, 1)
    else:
        pauldron(C, bark, w=7, h=3, d=7, top=-4, **P.rim(edge='b'))
        pauldron(C, bark, w=6, h=3, d=7, top=-1, out=-6)
        pauldron(C, moss, w=6, h=1, d=6, top=-5, out=-5)
        C.box('body', bark, -3.5, 1, -4, 7, 3, 1, **P.rim(edge='b'))
        C.box('body', bark, -2.5, 4, -4, 5, 3, 1)
        if t >= 2:
            C.box('body', P.trim, -1, 2, -5, 2, 2, 1, gem=P.stone)
        if t >= 3:
            for x, y in ((-5.5, -7), (-3.5, -8)): C.pair('right_arm', bud, x, y, -.5, 1, 2, 1)
            for x, y, z in ((-3, 8, -4), (2, 5, -5)): C.box('body', bud, x, y, z, 1, 1, 1)
    if t >= 4:
        branch = sym("""
#.............
.#....#.......
.##..#.....*..
..#.##..*..#..
..###..#..#...
...##.##.##...
....####.#....
.....######..b
.......#####.b""")
        art(C, 'body', 'xy', (-14, -10, 7), branch, {'#': (bark, 0, 1), '*': (P.glow, 0, 1), 'b': (bark, -3, 4)})
        for x, y in ((-12, -8), (10, -8), (-6, -6), (5, -6)): C.box('body', moss, x, y, 8, 2, 1, 1)
    # ---- leggings
    belt(L, moss, h=1, y=10.5)
    if t >= 1:
        L.pair('right_leg', moss, -3.5, -1, -3.5, 7, 4 + t, 7)
        L.pair('right_leg', bark, -4.5, -1, -2, 1, 4, 4, **P.rim(edge='b'))
    if t >= 3:
        L.pair('right_leg', bud, -5.5, 0, -.5, 1, 1, 1)
    # ---- boots
    cuff(B, moss if t == 0 else bark, 6, h=1 if t == 0 else 2)
    if t >= 1:
        art(B, 'right_leg', 'xz', (-4.5, 11, -4.5), """
#.......#
.........
.........
.........
.........
.........
.........
.........
#.......#""" if t < 3 else """
##.....##
#.......#
.........
.........
.........
.........
.........
#.......#
##.....##""", {'#': (P.wood, 0, 1)}, mirror=False)
        art(B, 'left_leg', 'xz', (-4.5, 11, -4.5), """
#.......#
.........
.........
.........
.........
.........
.........
.........
#.......#""" if t < 3 else """
##.....##
#.......#
.........
.........
.........
.........
.........
#.......#
##.....##""", {'#': (P.wood, 0, 1)}, mirror=False)
    if t >= 2:
        B.pair('right_leg', horn, -.5, 3, -5, 1, 2, 1)
    if t >= 3:
        B.pair('right_leg', bud, -.5, 2, -6, 1, 1, 1)


def dawn(H, C, L, B, P):
    """Dawn Order: witch-hunters of the sun. A wide-brimmed capotain with a buckled band, a
    capelet over silver pauldrons with a sun on the chest, long coat tails and riding boots.
    Ascendant adds a plume, Exalted a burning sun, Eternal a rayed halo and feathered wings."""
    t = P.t
    cloth, trim, plate = P.cloth, P.trim, P.plate
    sun = P.glow if t >= 3 else trim
    # ---- helmet
    if t == 0:
        H.c('head', cloth, 0, -5, 0, 12, 1, 12)
    else:
        r = 16 if t < 4 else 18
        H.c('head', cloth, 0, -5, 0, r, 1, r, **P.rim(edge='t'))
        H.box('head', cloth, -4.5, -12 - (t >= 2), -4.5, 9, 3 + (t >= 2), 9)
        H.c('head', trim if t >= 2 else P.leather, 0, -6, 0, 11, 1, 11)
        H.box('head', sun, -1, -8, -6, 2, 2, 1, **({'gem': P.stone} if t >= 2 else {}))
    if t >= 2:
        plume = """
..ww
.wwr
wwr.
wr..
w...""" if t == 2 else """
...www
..wwrr
.wwrr.
wwr...
wr....
w....."""
        art(H, 'head', 'zy', (-6.5, -9 - tall(plume), 0), plume, {'w': M('feather', 'parch' if t < 4 else 'snow'), 'r': M('feather', 'crimson')})
    if t >= 3:
        art(H, 'head', 'xy', (-2.5, -13.5, -5.5), """
#.#.#
.###.
##O##
.###.
#.#.#""", {'#': P.glow, 'O': M('glow', 'parch')})
    if t >= 4:
        art(H, 'head', 'xy', (-9, -17, 6.5), """
........#.........
...#....#....#....
....#...#...#.....
.....#.####.#.....
......##..##......
.....#......#.....
#####........#####
.....#......#.....
......##..##......
.....#.####.#.....
....#...#...#.....
...#....#....#....""", {'#': P.glow})
    # ---- chestplate
    if t == 0:
        collar(C, cloth, h=2)
    else:
        cape = M('cloth', 'crimson' if t >= 2 else cloth.ramp)
        pauldron(C, plate, w=6, h=3, d=8, top=-1.5, out=-6, **P.rim(edge='b'))
        pauldron(C, cape, w=7, h=3, d=7, top=-4.5, **P.rim(edge='b'))
        C.box('body', cape, -5.5, -1.5, 3.5, 11, 6 + 2 * t, 1, **P.rim(edge='b'))
        C.box('body', cape, -5, -3.5, 4.5, 10, 2, 1, **P.rim(edge='t'))
        art(C, 'body', 'xy', (-2, 1, -4), """
.##.
#**#
#**#
.##.""" if t >= 2 else """
.##.
####
####
.##.""", {'#': sun, '*': P.stone})
    if t >= 4:   # feathered wings: gilt coverts over long primaries
        wing = sym("""
..........ggg...
.......gggggggg.
....gggggggggg.b
..ggvvvvvvvgg..b
gggvvvvvvvvv...b
wwwwwwwwwww.....
wwwwwwwwwww.....
wwwwwwwwww......
wwwwwwwww.......
wwwwwwww........
wwwww.ww........
www.ww..........
ww..............
w...............""")
        art(C, 'body', 'xy', (-16, -10, 7), wing, {'w': (M('feather', 'snow'), .5, 1), 'v': (M('feather', 'parch'), .25, 1),
                                                    'g': (P.white, 0, 1), 'b': (plate, -3, 4)})
    # ---- leggings
    belt(L, P.leather, buckle=trim, **({'gem': P.stone} if t >= 2 else {}))
    if t >= 1:
        n = {1: 9, 2: 10, 3: 11, 4: 13}[t]
        tails(L, P.cloth, n, **(dict(bands=[(sun, -1)]) if t >= 2 else {}))
    if t >= 2:
        L.box('right_leg', P.leather, -4.5, 0, -1, 1, 6, 2)
        L.box('right_leg', P.wood, -4.5, -2, -1, 1, 2, 2)
    # ---- boots
    if t == 0:
        cuff(B, P.leather, 6)
    else:
        cuff(B, P.leather, 4, h=3, r=8, **P.rim(edge='t'))
        B.pair('right_leg', trim, -2.5, 8, -3.5, 5, 1, 1)
        if t >= 2: B.pair('right_leg', trim, -.5, 10, 3.5, 1, 1, 2)
        if t >= 3: B.pair('right_leg', sun, -.5, 10, 5.5, 1, 1, 1)
        if t >= 4:
            art(B, 'right_leg', 'zy', (-5, 6, 0), """
...ww
.wwww
www..""", {'w': M('feather', 'snow')}, mirror=True)


def tricorn(H, hat, trim=None):
    """A tricorn seen from above: a brim pointed at the front whose three edges turn up into walls.
    Interior brim cells are one pixel thick; the outline stands three pixels tall."""
    cells = {}
    W, D = 17, 18
    for j in range(D):
        hw = min(8.5, (j + .6) * 1.0)
        for i in range(W):
            if abs(i + .5 - W / 2) <= hw: cells[(i, j)] = 1
    out = {}
    for (i, j) in cells:
        x, z = i + .5 - W / 2, j + .5 - 11.5
        edge = any((i + a, j + b) not in cells for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        out[(i, j)] = 2 if edge else 0 if abs(x) < 5.5 and abs(z) < 5.5 else 1
    rows_b = '\n'.join(''.join('#' if out.get((i, j)) == 1 else '.' for i in range(W)) for j in range(D))
    rows_w = '\n'.join(''.join('#' if out.get((i, j)) == 2 else '.' for i in range(W)) for j in range(D))
    art(H, 'head', 'xz', (-W / 2, -6.5, -11.5), rows_b, {'#': hat})
    art(H, 'head', 'xz', (-W / 2, -9.5, -11.5), rows_w, {'#': (hat, 0, 3, dict(rim=trim, edge='t') if trim else {})})


def gunwarden(H, C, L, B, P):
    """Gunwardens: the hunters' artillery. A tricorn with brass goggles, a bandolier of shells
    under a leather capelet, a holstered pistol and pouches, buckled boots with spurs. Exalted
    lenses and shells burn; Eternal shoulders a long rifle under a clockwork halo."""
    t = P.t
    hat, trim, brass = P.cloth, P.trim, P.plate
    lens = M('gem', 'glass') if t < 3 else P.glow
    # ---- helmet
    if t == 0:
        H.c('head', P.leather, 0, -6.5, 0, 11, 1, 11)
        H.pair('head', brass, -3.5, -7.5, -6, 2, 2, 1, gem=lens)
    else:
        tricorn(H, hat, P.trim if t >= 2 else None)
        H.box('head', hat, -4.5, -12, -4.5, 9, 3, 9)
        art(H, 'head', 'xy', (-4, -11.5, -5.5), """
########
bL#bbL#b""" if t >= 2 else """
.##..##.
bL#bbL#b""", {'#': brass, 'b': brass, 'L': lens})
    if t >= 2:
        art(H, 'head', 'zy', (-7.5, -15, 0), """
..w
.ww
ww.
w..
w..""", {'w': M('feather', 'parch' if t < 4 else 'snow')})
    if t >= 4:
        r = 8
        art(H, 'head', 'xy', (-r - 1, -7 - r - 1, 7.5), """
........#........
.....#.###.#.....
....##.....##....
.###.........###.
..#...........#..
..#...........#..
.##...........##.
#...............#
##.............##
#...............#
.##...........##.
..#...........#..
..#...........#..
.###.........###.
....##.....##....
.....#.###.#.....
........#........""", {'#': brass})
        H.box('head', P.glow, -1, -8, 8.5, 2, 2, 1)
    # ---- chestplate
    if t == 0:
        art(C, 'body', 'xy', (-4, 0, -4), """
##......
.##.....
..##....
...##...
....##..
.....##.
......##""", {'#': P.leather})
    else:
        art(C, 'body', 'xy', (-4.5, 0, -4), """
##.........
.##........
..##.......
...##......
....##.....
.....##....
......##...
.......##..
........##.
.........##""", {'#': P.leather})
        shells = [(-3, 1), (-1, 3), (1, 5), (3, 7)] + ([(-2, 2), (0, 4), (2, 6)] if t >= 2 else [])
        for x, y in shells: C.box('body', lens if t >= 3 else trim, x, y - 1, -5, 1, 2, 1)
        pauldron(C, P.leather, w=7, h=3, d=7, top=-4, **P.rim(edge='b'))
        C.box('body', P.leather, -5.5, -1.5, 3.5, 11, 6 + t, 1, **P.rim(edge='b'))
    if t >= 2:
        C.box('right_arm', brass, -6, -6, -3.5, 6, 2, 7, gem=P.stone, gemfaces=('right', 'front'), **P.rim(edge='b'))
    if t >= 4:
        art(C, 'body', 'xy', (-9, -12, 4.5), """
iB..........
.ii.........
..ii........
...ii.......
....iB......
.....ii.....
......ii....
.......ww...
........www.
.........www
..........ww""", {'i': P.iron, 'B': brass, 'w': P.wood})
        art(C, 'body', 'xy', (-7, -5, 8), """
....#.##.#....
...##....##...
.##........##.
.#..........#.
##..........##
#............#
#............#
#............#
#............#
##..........##
.#..........#.
.##........##.
...##....##...
....#.##.#....""", {'#': P.white})
        C.box('body', P.glow, -1, 1, 8, 2, 2, 1)
        C.box('body', brass, -2, 1, 4, 4, 2, 4)
    # ---- leggings
    belt(L, P.leather, buckle=trim, **({'gem': P.stone} if t >= 2 else {}))
    if t >= 1:
        tails(L, P.leather, 6 + t, side=False, **(dict(bands=[(trim, -1)]) if t >= 2 else {}))
        L.box('right_leg', P.leather, -4.5, 0, -1.5, 1, 6, 3)
        L.box('right_leg', P.wood, -4.5, -2, -1, 1, 2, 2)
        for x in (-4.5, 2.5): L.box('body', P.leather, x, 11, -4.5, 2, 2, 1)
    if t >= 3:
        L.box('right_leg', P.glow, -5, 1, -.5, 1, 1, 1)
    # ---- boots
    cuff(B, P.leather, 5 if t else 6, h=2, r=8 if t else 7, **P.rim(edge='t'))
    if t >= 1:
        B.pair('right_leg', brass, -2.5, 9, -3.5, 5, 1, 1)
        B.pair('right_leg', brass, -.5, 10, 3.5, 1, 1, 2)
    if t >= 2: B.pair('right_leg', trim, -.5, 9.5, 5.5, 1, 2, 1)
    if t >= 3: B.pair('right_leg', lens, -.5, 9, -4.5, 1, 1, 1)


def arcanum(H, C, L, B, P):
    """Arcanum: scholar-mages of brass and glyph. A cowl with a brass monocle and circlet, an
    astrolabe pauldron over a glyph sash, robe panels and a hanging grimoire. Glyph cards orbit
    the Ascendant; Exalted glyphs burn; Eternal is ringed by an armillary of light."""
    t = P.t
    cloth, brass, parch = P.cloth, P.plate, M('cloth', 'parch')
    glyph = P.glow if t >= 3 else P.stone
    # ---- helmet
    H.box('head', brass, -3.5, -5, -6, 2, 2, 1, gem=M('gem', 'glass'))
    if t >= 1:
        hood(H, cloth, **P.rim(edge='b'))
        H.c('head', brass, 0, -10.5, 0, 9, 1, 9, gem=P.stone)
    if t >= 2:
        for x, y, z in ((-8, -10, -1), (7, -11, 0), (-1, -16, 6)):
            H.box('head', parch, x, y, z, 1 if abs(x) > 2 else 2, 2, 2 if abs(x) > 2 else 1,
                  emblem=(glyph, ['#']), embfaces=('right', 'left', 'front', 'back'))
    if t >= 3:
        art(H, 'head', 'xy', (-4.5, -13, -1), "#.#.#.#.#", {'#': (P.glow, 0, 2)})
    if t >= 4:
        crown_ring(H, P.white, 7.5, -13)
        halo(H, 'head', P.glow, 8, -6, 7.5)
    # ---- chestplate
    if t == 0:
        art(C, 'body', 'xy', (-3, 1, -4), """
##....
.##...
..##..
...##.""", {'#': parch})
    else:
        art(C, 'body', 'xy', (-4.5, 0, -4), """
##.........
###........
.###.......
..###......
...###.....
....###....
.....###...
......###..
.......###.
........##.""", {'#': parch})
        for x, y in ((-3, 1), (-1, 3), (1, 5), (3, 7)): C.box('body', glyph, x, y, -5, 1, 1, 1)
        pauldron(C, brass, w=6, h=3, d=7, top=-4, **P.rim(edge='b'))
        sides = ('right_arm', 'left_arm') if t >= 2 else ('right_arm',)
        for bone in sides:
            x = -6.5 if bone == 'right_arm' else 4.5
            art(C, bone, 'zy', (x, -9.5, -3.5), """
..###..
.#...#.
#..*..#
#.*O*.#
#..*..#
.#...#.
..###..""", {'#': (brass, 0, 2), '*': P.trim, 'O': glyph})
    if t >= 4:
        halo(C, 'body', P.white, 10, 3, 8)
        halo(C, 'body', P.glow, 7, 3, 9)
        C.box('body', M('glow', 'parch'), -1, 2, 8.5, 2, 2, 1)
    # ---- leggings
    belt(L, parch if t < 2 else brass, buckle=brass, h=1, y=10.5)
    if t >= 1:
        n = {1: 9, 2: 10, 3: 11, 4: 13}[t]
        L.pair('right_leg', cloth, -3, -1, -4, 6, n - 1, 1, emblem=(glyph, ['#.#', '.#.', '#.#'], 2) if t >= 2 else None)
        tails(L, cloth, n, **(dict(bands=[(P.trim, -1)]) if t >= 2 else {}))
        L.box('left_leg', M('leather', 'teal' if t < 4 else 'ink'), 4, -.5, -2, 1, 4, 4, emblem=(P.trim, ['.#.', '#O#']),
              embfaces=('left',))
        L.box('left_leg', parch, 5, 0, -1.5, 1, 3, 3)
    # ---- boots
    cuff(B, brass if t else cloth, 6, h=1)
    if t >= 1:
        toe(B, brass, w=3, h=1)
        cuff(B, cloth, 8, h=2, r=7)
    if t >= 3:
        B.pair('right_leg', P.glow, -.5, 2, -4.5, 1, 1, 1)


def nightblade(H, C, L, B, P):
    """Nightblades: the hunters' knives in the dark. A deep hood over a face mask with trailing
    scarf ends, chest straps hung with knives, thigh sheaths and wrapped boots. Exalted eyes burn
    red; Eternal wears a crown of void and a fan of blades on the back."""
    t = P.t
    cloth, plate, trim = P.cloth, P.plate, P.trim
    steel = M('metal', 'pewter' if t < 4 else 'parch')
    red = P.glow if t >= 3 else trim
    # ---- helmet
    H.box('head', plate, -4.5, -4, -6, 9, 4, 1, **P.rim(edge='t'))
    if t >= 1:
        hood(H, cloth, **P.rim(edge='b'))
        H.pair('head', cloth, -3, -2, 6, 2, 9 + t, 1)
    if t >= 3:
        H.box('head', P.glow, -3.5, -5, -6.5, 7, 1, 1)
        art(H, 'head', 'zy', (-6.5, -12, -3), """
.*
##
#.""", {'#': plate, '*': P.glow}, mirror=True)
    if t >= 4:
        art(H, 'head', 'xy', (-6, -15, 6.5), """
#....#....#.
#.#..#..#.#.
###.###.###.
############""", {'#': P.void})
        halo(H, 'head', P.glow, 7.5, -7, 7.5)
    # ---- chestplate
    if t == 0:
        art(C, 'body', 'xy', (-4, 1, -4), """
#.......
.#......
..#.....
...#....
....#...
.....#..""", {'#': P.leather})
        C.box('body', steel, 2, 4, -5, 1, 3, 1)
    else:
        art(C, 'body', 'xy', (-4.5, 0, -4), """
#.......#
.#.....#.
..#...#..
...#.#...
....#....
...#.#...
..#...#..
.#.....#.""", {'#': P.leather})
        knives = [(-3.5, 1), (2.5, 1)] + ([(-1.5, 5), (.5, 5)] if t >= 2 else [])
        for x, y in knives:
            C.box('body', steel, x, y, -5, 1, 3, 1)
            C.box('body', red if t >= 2 else P.leather, x, y - 1, -5, 1, 1, 1)
        C.box('body', cloth, 2.5, -1.5, 3.5, 2, 12 + t, 1, **P.rim(edge='b'))
        pauldron(C, plate, w=6, h=2, d=7, top=-3.5, out=-5, **P.rim(edge='b'))
    if t >= 4:
        fan = sym("""
s...............
.s.......s......
..s......s......
...s.....s....s.
....s....s...s..
.....s...s..s...
......s..s.s....
.......sssss...b
........hhhh...b""")
        art(C, 'body', 'xy', (-16, -11, 7), fan, {'s': (steel, 0, 1), 'h': (P.glow, 0, 1), 'b': (plate, -3, 4)})
    # ---- leggings
    belt(L, cloth, buckle=trim if t >= 2 else None, h=1, y=10.5)
    if t >= 1:
        L.pair('right_leg', P.leather, -4.5, 0, -1, 1, 5, 2)
        L.pair('right_leg', steel, -4.5, -2, -.5, 1, 2, 1)
        L.box('body', cloth, -6, 11, -1, 1, 4 + 2 * t, 2, **P.rim(edge='b'))
    if t >= 3:
        L.pair('right_leg', red, -5, 1, -.5, 1, 1, 1)
    # ---- boots
    cuff(B, cloth, 6, h=1)
    if t >= 1:
        cuff(B, cloth, 8, h=1, r=7)
        B.pair('right_leg', steel, -.5, 11, -5, 1, 1, 2)
    if t >= 3:
        B.pair('right_leg', red, -.5, 10, 3.5, 1, 1, 1)


def bjorn(H, C, L, B, P):
    """Bjornheim Hold: the bear-men of the Hallowed Pines. Initiate wears a bear-pelt cowl with round ears and bone fangs over a
    hide tunic under a fur collar; Adept a steel cap with a nasal bar and a mail aventail, a mail hauberk with a heavy fur
    collar, an axe and a drinking horn on the belt; Ascendant the bear-skull helm (bone dome, round ears, a long muzzle over
    the brow), steel pauldrons edged in bronze, a woad tabard and cape stubs; Exalted blackened metal with bronze plates, round
    bronze shoulder discs and woad rune plates that glow; Eternal carved oak and gold, a crown, a lion's ruff of pale fur and a
    great fur mantle over a long woad cape."""
    from bjorn_decor import BRONZE, DARK_OAK, WOAD
    from bjorn_gear import BONE, DARK_METAL, FUR, GLOW, GOLD, HIDE, PALE_FUR, PLATE
    t = P.t
    fur = M('fur', PALE_FUR if t == 4 else FUR)
    dfur = M('fur', FUR)
    hide = M('leather', HIDE)
    woad = M('cloth', WOAD)
    bronze = M('gold', GOLD if t == 4 else BRONZE)
    oak = M('wood', DARK_OAK)
    bone = M('bone', BONE)
    glow = M('glow', GLOW)
    dark = M('metal', DARK_METAL)
    steel = M('metal', PLATE)
    chain = M('chain', 'iron')
    inner = M('leather', HIDE)
    rimb = dict(rim=bronze, edge='tb')
    body = {0: hide, 1: steel, 2: steel, 3: dark, 4: oak}[t]
    # ---- helmet
    ear4 = """
.##.
#ii#
#ii#
.##."""
    ear5 = """
.###.
##i##
#iii#
##i##
.###."""

    def ears(m, big=False):
        art(H, 'head', 'xy', (-7.25 if big else -6.75, -12.5, -1.5), ear5 if big else ear4,
            {'#': (m, 0, 2), 'i': (inner, -.5, 1)}, mirror=True)

    if t == 0:       # the pelt cowl
        hood(H, fur)
        H.box('head', fur, -5, -8, -6.5, 10, 1, 1)
        H.pair('head', bone, -3.5, -7, -6.5, 1, 2, 1)
        H.pair('head', fur, -6.5, -4, -3.5, 1, 6, 7)
        ears(fur)
    elif t == 1:     # a steel cap with a conical crown
        for k, w in enumerate((11, 9, 7, 5)):
            H.box('head', steel, -w / 2, -10 - k, -w / 2, w, 1, w)
        H.box('head', bronze, -.5, -15, -.5, 1, 1, 1)
        H.box('head', bronze, -5.5, -7, -5.5, 11, 1, 11)
        H.box('head', steel, -1, -7, -6.5, 2, 5, 1)
        H.pair('head', fur, -6.5, -5.5, -3.5, 1, 3, 4)
        H.box('head', chain, -5.5, -3, 4.5, 11, 5, 1)
        H.pair('head', chain, -6, -3, -4, 1, 5, 8)
        ears(fur)
    else:            # the skull helm
        sk = bone if t == 2 else dark if t == 3 else oak
        H.box('head', sk, -5.5, -10, -5.5, 11, 1, 11)
        H.box('head', sk, -4.5, -11, -4.5, 9, 1, 9)
        H.box('head', sk, -3.5, -12, -3.5, 7, 1, 7)
        H.box('head', sk, -5.5, -9, -6.5, 11, 2, 1)                 # the brow ridge
        H.box('head', sk, -2, -9, -10.5, 4, 3, 4)                   # the muzzle over the brow
        H.box('head', M('void', 'obsid'), -1, -8.5, -11.5, 2, 1, 1) # the nose
        H.pair('head', bone if t < 4 else bronze, -1.5, -6, -10, 1, 1, 1)   # canines
        H.pair('head', steel if t == 2 else bronze if t == 3 else oak, -6, -5, -3.5, 1, 4, 6, **(rimb if t >= 3 else {}))
        if t < 4: H.box('head', chain, -5.5, -3, 4.5, 11, 5, 1)
        ears(bone if t == 2 else dark if t == 3 else bronze, big=t >= 3)
        if t == 2:
            H.pair('head', bronze, -6.2, -4.5, -3, 1, 1, 1)
            H.pair('head', bronze, -6.2, -2.5, -1, 1, 1, 1)
        if t >= 3:
            H.pair('head', glow, -3.5, -7, -6.5, 2, 1, 1)           # eyes lit by the runes
            if t == 3: H.box('head', bronze, -.5, -12.5, -4.5, 1, 2, 9)   # the crest
            H.pair('head', glow, -6.6, -4.5, -1, 1, 3, 1)             # rune strips on the cheek guards
        if t == 4:
            H.box('head', bronze, -4.5, -12.5, -4.5, 9, 1, 9)
            art(H, 'head', 'xy', (-3.5, -15, -4), "#.#.#.#\n#.#.#.#\n#######", {'#': (bronze, 0, 1)})
            art(H, 'head', 'xy', (-3.5, -15, 3), "#.#.#.#\n#.#.#.#\n#######", {'#': (bronze, 0, 1)})
            H.box('head', glow, -1, -12, -5.5, 2, 2, 1)             # the woad gem on the crown band
            H.pair('head', fur, -7.5, -3, -5, 2, 5, 10)            # the lion's ruff
            H.box('head', fur, -7.5, -3, 5, 15, 5, 2)
    # ---- chestplate
    def collar_ring(h, flare=0):
        m = fur if t != 3 else dfur
        collar(C, m, h=h, flare=flare)
        C.box('body', m, -5.5, 0, -4.5, 11, 3, 1)        # the front of the collar, under the chin
        C.pair('body', m, -6.5, -.5, -3.5, 1, 3, 7)      # and its sides
    straps = """
#......#
.#....#.
..#..#..
...##...
..#..#..
.#....#.
#......#"""
    if t == 0:
        collar_ring(2)
        pauldron(C, fur, w=6, h=3, d=6, top=-3.5, out=-5.5)
        art(C, 'body', 'xy', (-4, 1, -4), straps, {'#': hide})
        C.box('body', bronze, -1, 4, -4.5, 2, 2, 1)
    elif t == 1:
        collar_ring(3, 1)
        pauldron(C, chain, w=7, h=3, d=7, top=-3.5, out=-5.5)
        art(C, 'body', 'xy', (-4, 1, -4), straps, {'#': hide})
        C.box('body', bronze, -1, 4, -4.5, 2, 2, 1)
    elif t == 2:
        collar_ring(3, 1)
        pauldron(C, steel, w=8, h=4, d=8, top=-4.5, out=-6.5, **rimb)
        pauldron(C, steel, w=7, h=2, d=7, top=-.5, out=-6, **rimb)
        C.box('body', woad, -2, 1.5, -3.5, 4, 9, 1, **rimb)
        C.box('body', woad, -4.5, -1, 3.5, 9, 9, 1, **rimb)
        for x in (-4, 3): C.box('body', bronze, x, 3, -3.7, 1, 1, 1)
    elif t == 3:
        collar_ring(3, 1)
        pauldron(C, dark, w=6, h=2, d=7, top=-4.5, out=-5.5, **rimb)
        disc = """
..###..
.#####.
#######
###*###
#######
.#####.
..###.."""
        art(C, 'right_arm', 'zy', (-6.5, -5, -3.5), disc, {'#': (bronze, 0, 1), '*': (glow, -.5, 2)}, mirror=True)
        C.box('body', bronze, -3, 1, -3.5, 6, 6, 1, emblem=(glow, ['#.#.#', '.###.', '..#..', '..#..', '..#..']), **rimb)
        C.box('body', woad, -4.5, -1, 3.5, 9, 13, 1, **rimb)
    else:
        collar_ring(4, 2)
        pauldron(C, fur, w=9, h=5, d=9, top=-5.5, out=-7.5)
        pauldron(C, fur, w=8, h=3, d=8, top=-.5, out=-7)
        C.box('body', fur, -6, 1.5, 3, 12, 8, 2)
        C.box('body', woad, -4, 5, 5, 8, 14, 1, rim=bronze, edge='b')
        C.box('body', oak, -3.5, 1, -3.5, 7, 7, 1, emblem=(glow, ['#.#.#', '.###.', '..#..', '..#..', '..#..']), **rimb)
        art(C, 'right_arm', 'zy', (-8, -6, -3), "..###..\n.#####.\n#######\n#######\n.#####.", {'#': (bronze, 0, 1)}) if False else None
    # ---- leggings
    belt(L, hide if t < 3 else dark, buckle=bronze, **({'gem': glow} if t >= 3 else {}))
    if t == 0:
        L.box('body', fur, -3, 12, -3.5, 6, 4, 1)
        L.box('body', fur, -3, 12, 2.5, 6, 4, 1)
        cuff(L, hide, 4, h=1)
        cuff(L, hide, 7, h=1)
    if t in (1, 2):
        L.pair('right_leg', chain, -3.5, -1, -3.5, 7, 5, 7)
    if t >= 1:
        axe = """
.###
.##.
.#..
.#..
.#..
.#.."""
        art(L, 'body', 'zy', (5.5, 9, -2), axe, {'#': (steel if t < 4 else bronze, 0, 1)})
        horn = """
..##.
.##..
##..."""
        art(L, 'body', 'zy', (-6.5, 10, -2), horn, {'#': (bone, 0, 1)})
    if t == 2:
        L.pair('right_leg', steel, -3, -.5, -4, 6, 3, 1, **rimb)
        L.pair('right_leg', steel, -2.5, 2.5, -4, 5, 2, 1, **rimb)
        L.box('body', woad, -3, 12, -4, 6, 6, 1, **rimb)
    if t == 3:
        L.pair('right_leg', dark, -3.5, -1, -3.5, 7, 3, 7, **rimb)
        L.pair('right_leg', bronze, -2, 2, -3.5, 3, 4, 1, emblem=(glow, ['#', '#', '#']))
        L.box('body', woad, -3, 12, -4, 6, 8, 1, **rimb)
        L.box('body', woad, -3, 12, 3, 6, 8, 1, **rimb)
    if t == 4:
        L.pair('right_leg', fur, -3.5, -1, -3.5, 7, 8, 7)
        L.pair('right_leg', oak, -3, -1.5, -4, 6, 3, 1, rim=bronze, edge='tb')
        L.pair('right_leg', bronze, -2, 2, -4.5, 3, 4, 1, emblem=(glow, ['#', '#', '#']))
        L.box('body', woad, -3, 12, -4, 6, 9, 1, rim=bronze, edge='b')
        L.box('body', woad, -3, 12, 3, 6, 11, 1, rim=bronze, edge='b')
    # ---- boots
    if t == 0:
        cuff(B, fur, 5, h=3, r=8)
        cuff(B, hide, 9, h=1)
        toe(B, hide, w=5, h=2)
    elif t == 1:
        cuff(B, fur, 5, h=2, r=8)
        cuff(B, chain, 8, h=1)
        toe(B, steel, w=5, h=3)
    elif t == 2:
        cuff(B, fur, 4, h=2, r=8)
        B.pair('right_leg', steel, -2, 6, -3.5, 4, 4, 1, **rimb)
        cuff(B, bronze, 10, h=1, r=7)
        toe(B, steel, w=5, h=1)
    elif t == 3:
        cuff(B, dfur, 4, h=2, r=8)
        B.pair('right_leg', dark, -2, 6, -3.5, 4, 5, 1, **rimb)
        B.pair('right_leg', glow, -.5, 7, -4.5, 1, 3, 1)
        B.pair('right_leg', bronze, -.5, 10, 3.5, 1, 1, 2)
        toe(B, bronze, w=5, h=2)
    else:
        cuff(B, fur, 4, h=3, r=9)
        B.pair('right_leg', oak, -2, 6, -3.5, 4, 4, 1, **rimb)
        B.pair('right_leg', glow, -.5, 7, -4.5, 1, 2, 1)
        cuff(B, bronze, 10, h=1, r=7)
        toe(B, bronze, w=5, h=1)


DESIGNS = {f.__name__: f for f in (vesper, strigoi, lilin, draugr, frost, moonhowl, bloodmaw, thornhide, dawn, gunwarden, arcanum, nightblade, bjorn)}


def build(s, t):
    P = Pal(s, t)
    pieces = [Piece(f'armor_{TIERS[t]}{s}_{k}') for k in PIECES]
    DESIGNS[s](*pieces, P)
    return pieces


def main(only=None):
    warn = []
    for s in only or SETS_ALL:
        if s not in DESIGNS: continue
        for t in range(5):
            for p in build(s, t):
                if not p.boxes: continue
                warn += p.lint()
                n, rows = p.save()
                print(f'{p.name}: {n} cubes, texture rows {rows}')
    for w in warn: print('warning:', w)
    subprocess.run([sys.executable, str(BB / 'export.py')], check=True)
    if not only: icons()


# ---------------------------------------------------------------- review renderer
# A player in vanilla proportions wearing the flat armour textures, with the exported rigs on top.

PLAYER = {  # pivot, skin boxes (u, v, x, y, z, w, h, d, inflate, mirror)
    'head': ((0, 0, 0), [(0, 0, -4, -8, -4, 8, 8, 8, 0, 0), (32, 0, -4, -8, -4, 8, 8, 8, .5, 0)]),
    'body': ((0, 0, 0), [(16, 16, -4, 0, -2, 8, 12, 4, 0, 0), (16, 32, -4, 0, -2, 8, 12, 4, .25, 0)]),
    'right_arm': ((-5, 2, 0), [(40, 16, -3, -2, -2, 4, 12, 4, 0, 0), (40, 32, -3, -2, -2, 4, 12, 4, .25, 0)]),
    'left_arm': ((5, 2, 0), [(32, 48, -1, -2, -2, 4, 12, 4, 0, 0), (48, 48, -1, -2, -2, 4, 12, 4, .25, 0)]),
    'right_leg': ((-1.9, 12, 0), [(0, 16, -2, 0, -2, 4, 12, 4, 0, 0), (0, 32, -2, 0, -2, 4, 12, 4, .25, 0)]),
    'left_leg': ((1.9, 12, 0), [(16, 48, -2, 0, -2, 4, 12, 4, 0, 0), (0, 48, -2, 0, -2, 4, 12, 4, .25, 0)]),
}
ARMOR = {  # piece: layer, [(bone, u, v, x, y, z, w, h, d, inflate, mirror)]
    'helmet': ('humanoid', [('head', 0, 0, -4, -8, -4, 8, 8, 8, 1, 0), ('head', 32, 0, -4, -8, -4, 8, 8, 8, 1.5, 0)]),
    'chestplate': ('humanoid', [('body', 16, 16, -4, 0, -2, 8, 12, 4, 1, 0), ('right_arm', 40, 16, -3, -2, -2, 4, 12, 4, 1, 0),
                                ('left_arm', 40, 16, -1, -2, -2, 4, 12, 4, 1, 1)]),
    'leggings': ('humanoid_leggings', [('body', 16, 16, -4, 0, -2, 8, 12, 4, .5, 0), ('right_leg', 0, 16, -2, 0, -2, 4, 12, 4, .4, 0),
                                       ('left_leg', 0, 16, -2, 0, -2, 4, 12, 4, .4, 1)]),
    'boots': ('humanoid', [('right_leg', 0, 16, -2, 0, -2, 4, 12, 4, .9, 0), ('left_leg', 0, 16, -2, 0, -2, 4, 12, 4, .9, 1)]),
}
_skin = None


def skin():
    global _skin
    if _skin is None:
        try:
            with zipfile.ZipFile(JAR) as z:
                _skin = Image.open(io.BytesIO(z.read('assets/minecraft/textures/entity/player/wide/steve.png'))).convert('RGBA')
        except (OSError, KeyError):
            _skin = Image.new('RGBA', (64, 64), (150, 120, 100, 255))
    return _skin


def Rm(x, y, z):
    import numpy as np
    x, y, z = map(math.radians, (x, y, z))
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    return np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ \
        np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])


POSE = {'right_arm': (0, 0, 6), 'left_arm': (0, 0, -6), 'right_leg': (0, 0, 1), 'left_leg': (0, 0, -1), 'head': (0, 0, 0)}


def dressed(s, tier, pieces=PIECES):
    """Box list of a player wearing the given pieces: (bone, texture, u, v, x, y, z, w, h, d, inflate, mirror)."""
    out = [(b, skin(), *bx) for b, (_, bxs) in PLAYER.items() for bx in bxs]
    prefix = TIERS[tier] + s
    for piece in pieces:
        layer, bxs = ARMOR[piece]
        tex = Image.open(ASSETS / 'textures/entity/equipment' / layer / (prefix + '.png')).convert('RGBA')
        out += [(b[0], tex, *b[1:]) for b in bxs]
        name = f'armor_{prefix}_{piece}'
        rp = ASSETS / 'rigs' / (name + '.json')
        if rp.exists():
            rig = json.loads(rp.read_text())
            rt = Image.open(ASSETS / 'textures/entity' / (name + '.png')).convert('RGBA')
            for part in rig['parts']:
                for u, v, x, y, z, w, h, d in part['boxes']:
                    out.append((part['name'], rt, u, v, x, y, z, w, h, d, 0, 0))
    return out


def render(boxes, yaw=0., pitch=8., S=5, pose=POSE):
    import numpy as np
    V = Rm(pitch, 0, 0) @ Rm(0, yaw, 0)
    Ld = np.array([-.45, -1., -.6]); Ld /= np.linalg.norm(Ld)
    W, H = 44 * S, 54 * S
    ox, oy = W / 2, 25 * S
    img = np.zeros((H, W, 4), np.uint8)
    zb = np.full((H, W), np.inf)
    arrays = {}
    for bone, tex, u, v, x, y, z, w, h, d, g, mir in boxes:
        T = arrays.setdefault(id(tex), np.asarray(tex))
        piv = np.array(PLAYER[bone][0], float)
        M_ = Rm(*pose.get(bone, (0, 0, 0)))
        X0, Y0, Z0, X1, Y1, Z1 = x - g, y - g, z - g, x + w + g, y + h + g, z + d + g
        w, h, d = int(w), int(h), int(d)
        rects = dict(front=(u + d, v + d, w, h), back=(u + 2 * d + w, v + d, w, h), right=(u, v + d, d, h),
                     left=(u + d + w, v + d, d, h), top=(u + d, v, w, d), bottom=(u + d + w, v, w, d))
        if mir: rects['right'], rects['left'] = rects['left'], rects['right']
        spec = [((X0, Y0, Z0), (X1, Y0, Z0), (X0, Y1, Z0), 'front', (0, 0, -1)),
                ((X1, Y0, Z1), (X0, Y0, Z1), (X1, Y1, Z1), 'back', (0, 0, 1)),
                ((X0, Y0, Z1), (X0, Y0, Z0), (X0, Y1, Z1), 'right', (-1, 0, 0)),
                ((X1, Y0, Z0), (X1, Y0, Z1), (X1, Y1, Z0), 'left', (1, 0, 0)),
                ((X0, Y0, Z1), (X1, Y0, Z1), (X0, Y0, Z0), 'top', (0, -1, 0)),
                ((X0, Y1, Z1), (X1, Y1, Z1), (X0, Y1, Z0), 'bottom', (0, 1, 0))]
        if mir:  # vanilla mirror: geometry mirrored, every face's texture flipped across u
            spec = [((X1 + X0 - a[0], a[1], a[2]), (X1 + X0 - b[0], b[1], b[2]), (X1 + X0 - c[0], c[1], c[2]), f,
                     (-n[0], n[1], n[2])) for a, b, c, f, n in spec]
        for P0, P1, P2, f, n in spec:
            nw = M_ @ np.array(n, float)
            if (V @ nw)[2] >= -1e-6: continue
            b = min(1., .55 + .5 * max(0., float(nw @ Ld)) + .1 * max(0., -float(nw[1])))
            p0, p1, p2 = [V @ (piv + M_ @ np.array(q, float)) for q in (P0, P1, P2)]
            p0, p1, p2 = [np.array([q[0] * S + ox, q[1] * S + oy, q[2]]) for q in (p0, p1, p2)]
            e1, e2 = p1 - p0, p2 - p0
            det = e1[0] * e2[1] - e1[1] * e2[0]
            if abs(det) < 1e-9: continue
            cs = [p0, p1, p2, p1 + e2]
            xa = max(0, int(math.floor(min(c[0] for c in cs)))); xb = min(W, int(math.ceil(max(c[0] for c in cs))))
            ya = max(0, int(math.floor(min(c[1] for c in cs)))); yb = min(H, int(math.ceil(max(c[1] for c in cs))))
            if xa >= xb or ya >= yb: continue
            ys, xs = np.mgrid[ya:yb, xa:xb]
            dx, dy = xs + .5 - p0[0], ys + .5 - p0[1]
            a = (dx * e2[1] - dy * e2[0]) / det
            c = (e1[0] * dy - e1[1] * dx) / det
            m = (a >= 0) & (a < 1) & (c >= 0) & (c < 1)
            if not m.any(): continue
            tu, tv, tw, th = rects[f]
            ia = np.floor(a * tw).astype(int)
            if mir: ia = tw - 1 - ia
            tx = np.clip(tu + ia, 0, T.shape[1] - 1)
            ty = np.clip((tv + np.floor(c * th)).astype(int), 0, T.shape[0] - 1)
            col = T[ty, tx]
            m &= col[..., 3] > 25
            dep = p0[2] + a * e1[2] + c * e2[2]
            m &= dep < zb[ya:yb, xa:xb]
            zb[ya:yb, xa:xb][m] = dep[m]
            sh = np.clip(col[..., :3] * b, 0, 255).astype(np.uint8)
            img[ya:yb, xa:xb][m] = np.concatenate([sh, np.full(sh.shape[:2] + (1,), 255, np.uint8)], -1)[m]
    return Image.fromarray(img, 'RGBA')


def cell(img, label, bg=(38, 32, 46, 255)):
    out = Image.new('RGBA', (img.width, img.height + 16), bg)
    d = ImageDraw.Draw(out)
    for j in range(out.height):
        k = j / out.height
        d.line([(0, j), (out.width, j)], fill=(int(46 - 16 * k), int(38 - 14 * k), int(56 - 16 * k), 255))
    out.alpha_composite(img, (0, 0))
    d.text((4, img.height + 1), label, fill=(226, 214, 190, 255), font=ImageFont.load_default(size=12))
    return out


def grid_sheet(rows, gap=4, bg=(16, 12, 20, 255)):
    W = max(sum(c.width for c in r) + gap * (len(r) + 1) for r in rows)
    H = sum(max(c.height for c in r) for r in rows) + gap * (len(rows) + 1)
    out = Image.new('RGBA', (W, H), bg)
    y = gap
    for r in rows:
        x = gap
        for c in r:
            out.alpha_composite(c, (x, y)); x += c.width + gap
        y += max(c.height for c in r) + gap
    return out


def review(out, sets=SETS_ALL):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    for s in sets:
        rows = []
        for t in range(5):
            bx = dressed(s, t)
            rows.append([cell(render(bx, 0, 6, 5), f'{TIER_NAME[t]} front'), cell(render(bx, -38, 12, 5), '3/4'),
                         cell(render(bx, 150, 10, 5), 'back'), cell(render(bx, 90, 4, 5), 'side')])
        grid_sheet(rows).save(out / f'{s}.png')
        print('review', s)


def gallery():
    """docs/gallery/armor-3d-0.3.png: every set at every tier, three-quarter front and back."""
    rows = []
    for s in SETS_ALL:
        row = []
        for t in range(5):
            bx = dressed(s, t)
            pair = grid_sheet([[cell(render(bx, -38, 12, 4), f'{s} {TIER_NAME[t]}'), cell(render(bx, 150, 10, 4), 'back')]], 0)
            row.append(pair)
        rows.append(row)
    out = ROOT / 'docs/gallery/armor-3d-0.3.png'
    grid_sheet(rows, 6).convert('RGB').save(out)
    print('gallery', out)


# ---------------------------------------------------------------- inventory icons
# Every tiered blade and armour icon is redrawn inside vanilla's own footprint: the blade on
# iron_sword's silhouette (diagonal, 2-3 px blade, compact guard), the armour on the iron
# helmet, chestplate, leggings and boots masks, so nothing looks bigger than vanilla gear in a
# slot. Sets differ by palette and motif, tiers by fittings: Initiate plain dark iron, Adept the set
# trim, Ascendant gilt and a cut gem, Exalted a glowing fuller and gem light, Eternal white gold
# over void. Socket overlays are re-placed on the new drawings.

ITEM = ASSETS / 'textures/item'
HEADS = {'vesper': 'crest', 'strigoi': 'ears', 'lilin': 'circlet', 'draugr': 'greathelm', 'frost': 'wolf', 'moonhowl': 'ears',
         'bloodmaw': 'horns', 'thornhide': 'antlers', 'dawn': 'hat', 'gunwarden': 'tricorn', 'arcanum': 'hood', 'nightblade': 'mask', 'bjorn': 'ears'}
CLOTH_BODY = {'strigoi', 'lilin', 'dawn', 'gunwarden', 'arcanum'}
CHEST = {'vesper': 'collar', 'strigoi': 'ribs', 'lilin': 'stripe', 'draugr': 'stripe', 'frost': 'collar', 'moonhowl': 'gem',
         'bloodmaw': 'cross', 'thornhide': 'ribs', 'dawn': 'gem', 'gunwarden': 'diag', 'arcanum': 'diag', 'nightblade': 'cross', 'bjorn': 'collar'}
_jar = {}


def vanilla(name):
    if name not in _jar:
        with zipfile.ZipFile(JAR) as z:
            _jar[name] = Image.open(io.BytesIO(z.read(f'assets/minecraft/textures/item/{name}.png'))).convert('RGBA')
    return _jar[name]


def levels(im):
    """Vanilla pixels as ramp levels 0..5 by brightness rank (outline 0, highlight 5)."""
    lum = lambda p: .3 * p[0] + .59 * p[1] + .11 * p[2]
    vals = sorted({round(lum(im.getpixel((x, y)))) for x in range(16) for y in range(16) if im.getpixel((x, y))[3]})
    out = {}
    for x in range(16):
        for y in range(16):
            p = im.getpixel((x, y))
            if p[3]:
                k = vals.index(round(lum(p)))
                out[(x, y)] = 0 if k == 0 else 1 + round(4 * (k - 1) / max(1, len(vals) - 2))
    return out


def paint_icon(cells):
    im = Image.new('RGBA', (16, 16))
    for (x, y), (r, lv) in cells.items():
        if 0 <= x < 16 and 0 <= y < 16:
            im.putpixel((x, y), rgb(ramp(r)[max(0, min(5, lv))]) + (255,))
    return im


def blade_icon(s, t):
    if s == 'bjorn':        # the clan's blades are greataxes, drawn by tools/lineage.py on the vanilla axe's footprint
        from lineage import greataxe
        return greataxe(t)
    _, (steel, guard, grip, stone) = kit(s, t)
    base = vanilla('iron_sword')
    lv = levels(base)
    cells = {}
    for (x, y), l in lv.items():
        p = base.getpixel((x, y))
        brown = p[0] - p[2] > 25
        if brown: cells[(x, y)] = (grip, min(5, l + 1) if l else 0)
        elif x <= 2 and y >= 13: cells[(x, y)] = (guard, l)
        elif x - y <= -3: cells[(x, y)] = (guard, l)
        else: cells[(x, y)] = (steel, l)
    if t >= 2:
        for x, y in ((2, 6), (9, 13), (1, 14)): cells[(x, y)] = (stone, 4)
    if t >= 3:   # the fuller burns with the pact gem
        for (x, y), (r, l) in list(cells.items()):
            if r == steel and l == 4 and x - y > -2: cells[(x, y)] = (stone, 4 if t == 3 else 5)
    if t >= 4:
        cells[(15, 0)] = (stone, 5); cells[(14, 0)] = ('parch', 5)
    return paint_icon(cells)


def armor_icon(s, piece, t):
    (plate, cloth, trim, stone), _ = kit(s, t)
    body = cloth if s in CLOTH_BODY and piece != 'boots' else plate
    if piece == 'helmet' and HEADS[s] in ('ears', 'hood', 'mask', 'wolf'): body = cloth if s != 'frost' else plate
    base = vanilla('iron_' + piece)
    lv = levels(base)
    cells = {k: (body, l) for k, l in lv.items()}
    inner = {k for k, l in lv.items() if l > 0}
    xs = [x for x, _ in lv]; ys = [y for _, y in lv]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    tr = lambda k, l=3: (trim, l) if t else (plate, l + 1)

    def put(x, y, r, l):
        if x0 <= x <= x1 and y0 <= y <= y1: cells[(x, y)] = (r, l)
    if piece == 'helmet':
        kind = HEADS[s]
        if kind in ('hat', 'tricorn'):
            cells = {}
            for y in range(3, 8):
                for x in range(5 - (y > 5), 11 + (y > 5)):
                    edge = x in (5 - (y > 5), 10 + (y > 5)) or y == 3
                    cells[(x, y)] = (cloth, 0 if edge else 4 if x < 7 else 3)
            for x in range(3, 13):
                cells[(x, 8)] = (cloth, 2); cells[(x, 9)] = (cloth, 0)
            cells[(3, 8)] = cells[(12, 8)] = (cloth, 0)
            if kind == 'tricorn':
                for x, y in ((3, 7), (12, 7), (3, 6), (12, 6)): cells[(x, y)] = (cloth, 0 if y == 6 else 3)
                for x in (6, 9): cells[(x, 7)] = (stone if t else plate, 4)
                cells[(7, 7)] = cells[(8, 7)] = (plate, 3)
            else:
                for x in range(5, 11): cells[(x, 6)] = (trim if t else plate, 3 + (x < 7))
                cells[(7, 6)] = cells[(8, 6)] = (stone, 4)
            if t >= 2:
                for x in range(4, 12): cells[(x, 8)] = (trim, 4 if x < 8 else 3)
            if t >= 3:
                cells[(10, 3)] = (stone, 5); cells[(11, 4)] = (trim, 4); cells[(10, 4)] = (trim, 3)
        else:
            if kind in ('greathelm', 'mask'):   # closed face
                for x in range(4, 12):
                    for y in (9, 10):
                        if (x, y) not in cells: cells[(x, y)] = (plate, 3 if kind == 'greathelm' else 2)
                for x in range(4, 12): cells[(x, 11)] = (plate, 0)
                if kind == 'greathelm':
                    for x in range(5, 11): cells[(x, 8)] = (plate, 0)
                    cells[(7, 9)] = cells[(8, 9)] = (plate, 0)
            if kind == 'crest':
                for y in range(3, 8): cells[(7, y)] = tr(0, 4); cells[(8, y)] = tr(0, 3)
            if kind == 'circlet':
                for x in range(4, 12): cells[(x, 6)] = tr(0, 4 if x < 8 else 3)
                cells[(7, 6)] = cells[(8, 6)] = (stone, 4)
            if kind in ('ears', 'wolf'):
                for x, y in ((4, 3), (11, 3), (4, 4), (11, 4), (3, 3), (12, 3)): cells[(x, y)] = (body if kind == 'ears' else cloth, 0 if (x in (3, 12)) else 3)
            if kind in ('horns', 'antlers') and t:
                hm = 'bone' if t < 4 else 'ivory'
                for x, y in ((3, 3), (3, 4), (4, 5), (12, 3), (12, 4), (11, 5)): cells[(x, y)] = (hm, 4 if x < 8 else 3)
                if kind == 'antlers':
                    for x, y in ((5, 3), (10, 3)): cells[(x, y)] = (hm, 4)
            if kind == 'wolf':
                for y in range(5, 9): cells[(7, y)] = ('bone', 4); cells[(8, y)] = ('bone', 3)
            if s == 'moonhowl':
                for x, y in ((7, 5), (6, 6), (6, 7), (7, 8)): cells[(x, y)] = tr(0, 4)
            if kind == 'hood' and (5, 8) in cells or kind == 'hood':
                cells[(5, 9)] = (trim if t else plate, 4); cells[(5, 8)] = (trim if t else plate, 3)
            if t >= 2:
                cells[(7, 4)] = (stone, 4); cells[(8, 4)] = (stone, 3)
            if t >= 3:
                for x, y in ((3, 3), (12, 3)):
                    if (x, y) in cells: cells[(x, y)] = (stone, 5)
                if kind == 'greathelm' or kind == 'mask':
                    for x in (5, 6, 9, 10): cells[(x, 9)] = (stone, 5)
            if t >= 4:
                for x in range(5, 11): cells[(x, 3)] = ('parch', 5 if x < 8 else 4)
    elif piece == 'chestplate':
        motif = CHEST[s]
        if t:
            if motif == 'collar':
                for (x, y) in list(inner):
                    if y <= 3: put(x, y, ('fur' if s == 'frost' else trim), 4 if x < 8 else 3)
            if motif == 'stripe':
                for y in range(3, 14):
                    if (7, y) in inner: put(7, y, trim if s != 'draugr' else cloth, 4); put(8, y, trim if s != 'draugr' else cloth, 3)
            if motif == 'ribs':
                for y in (5, 7, 9):
                    for x in range(4, 12):
                        if (x, y) in inner and x not in (7, 8): put(x, y, 'bone' if s == 'strigoi' else trim, 4 if x < 8 else 3)
            if motif in ('cross', 'diag'):
                for k in range(9):
                    for x, y in ((3 + k, 4 + k),) + (((12 - k, 4 + k),) if motif == 'cross' else ()):
                        if (x, y) in inner: put(x, y, trim if s != 'nightblade' else 'leather', 3)
        if motif in ('gem', 'collar') or t >= 2:
            put(7, 6, stone, 5 if t >= 3 else 4); put(8, 6, stone, 3); put(7, 7, stone, 3); put(8, 7, stone, 2)
        if t >= 4:
            for (x, y) in inner:
                if (x, y + 1) not in lv or (x - 1, y) not in lv: cells[(x, y)] = ('parch', 4)
    elif piece == 'leggings':
        if t:
            for (x, y) in inner:
                if y <= y0 + 1: cells[(x, y)] = (trim, 4 if x < 8 else 3)
        if t >= 2:
            put(5, 8, stone, 4); put(10, 8, stone, 4)
        if t >= 3:
            put(7, 3, stone, 5); put(8, 3, stone, 4)
        if t >= 4:
            for (x, y) in inner:
                if (x - 1, y) not in lv or (x + 1, y) not in lv: cells[(x, y)] = ('parch', 4)
    else:
        if t:
            ys_ = sorted({y for _, y in inner})
            for (x, y) in inner:
                if y in ys_[:2]: cells[(x, y)] = ('fur' if s == 'frost' else trim, 4 if x < 8 else 3)
        if t >= 2:
            for (x, y) in inner:
                if y == y1 - 1 and lv[(x, y)] >= 3: cells[(x, y)] = (stone, 4)
        if t >= 4:
            for (x, y) in inner:
                if y == y1 - 2: cells[(x, y)] = ('parch', 4)
    return paint_icon(cells)


def socket_spots(images):
    """Three socket spots whose 2x2 corner is opaque and not outline in every tier's drawing."""
    def solid(im, x, y):
        p = im.getpixel((x, y))
        return p[3] and sum(p[:3]) > 90
    spots = []
    for y in range(15):
        for x in range(15):
            if all(solid(im, i, j) for im in images for i, j in ((x, y), (x + 1, y), (x, y + 1))):
                spots.append((abs(x - 7.5) + abs(y - 7.5), x, y))
    for gap in (4, 3, 2, 1):
        chosen = []
        for _, x, y in sorted(spots):
            if all(abs(x - a) + abs(y - b) >= gap for a, b in chosen): chosen.append((x, y))
            if len(chosen) == 3: return chosen
    raise ValueError('no socket room')


VANILLA_BOX = {'helmet': (3, 3, 13, 12), 'chestplate': (1, 2, 15, 15), 'leggings': (3, 2, 13, 14), 'boots': (1, 3, 15, 13)}


def fit_boots(src):
    """Boots are two shapes: each boot is fitted on its own into one half of vanilla's box, so
    the gap between them survives."""
    a = src.getchannel('A')
    cols = [any(a.getpixel((x, y)) for y in range(16)) for x in range(16)]
    runs, x = [], 0
    while x < 16:
        if cols[x]:
            start = x
            while x < 16 and cols[x]:
                x += 1
            runs.append((start, x))
        x += 1
    if len(runs) != 2:
        box = a.getbbox()
        mid = (box[0] + box[2]) // 2
        runs = [(box[0], mid), (mid, box[2])]
    out = Image.new('RGBA', (16, 16))
    for (x0, x1), half in zip(runs, ((1, 3, 7, 13), (9, 3, 15, 13))):
        piece = Image.new('RGBA', (16, 16))
        piece.paste(src.crop((x0, 0, x1, 16)), (x0, 0))
        VANILLA_BOX['_half'] = half
        fitted = fit_icon(piece, '_half')
        out.alpha_composite(fitted)
    return out


def fit_icon(src, part):
    """Shrinks a 16x16 icon into vanilla's box for the piece, keeping it pixel art: every target
    pixel takes the most common opaque colour of the source pixels it covers, the shape comes from
    an alpha majority, and the outline is redrawn in the icon's own darkest edge colour."""
    from collections import Counter
    box = src.getchannel('A').getbbox()
    if box is None:
        return src
    x0, y0, x1, y1 = box
    bx0, by0, bx1, by1 = VANILLA_BOX[part]
    tw, th = bx1 - bx0, by1 - by0
    sw, sh = x1 - x0, y1 - y0
    if sw <= tw and sh <= th:
        out = Image.new('RGBA', (16, 16))
        out.paste(src.crop(box), (bx0 + (tw - sw) // 2, by0 + (th - sh) // 2))
        return out
    px = src.load()
    edge = Counter()
    for y in range(16):
        for x in range(16):
            if px[x, y][3] and any(not (0 <= x + dx < 16 and 0 <= y + dy < 16) or not px[x + dx, y + dy][3]
                                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                edge[px[x, y][:3]] += 1
    outline = min(edge, key=lambda c: sum(c)) if edge else (20, 14, 20)
    out = Image.new('RGBA', (16, 16))
    op = out.load()
    for ty in range(th):
        for tx in range(tw):
            ax, bx = x0 + tx * sw / tw, x0 + (tx + 1) * sw / tw
            ay, by = y0 + ty * sh / th, y0 + (ty + 1) * sh / th
            colours, filled, total = Counter(), 0, 0
            for sy in range(int(ay), max(int(ay) + 1, int(by + .999))):
                for sx in range(int(ax), max(int(ax) + 1, int(bx + .999))):
                    if sx >= 16 or sy >= 16:
                        continue
                    total += 1
                    c = px[sx, sy]
                    if c[3]:
                        filled += 1
                        # Interior colours count double so the outline does not swallow details.
                        colours[c[:3]] += 1 if c[:3] == outline else 2
            if total and filled * 2 >= total:
                op[bx0 + tx, by0 + ty] = colours.most_common(1)[0][0] + (255,)
    for y in range(16):
        for x in range(16):
            if op[x, y][3] and any(not (0 <= x + dx < 16 and 0 <= y + dy < 16) or not op[x + dx, y + dy][3]
                                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                op[x, y] = outline + (255,)
    return out


# The unique armour drawings sprites.py makes, kept aside so fitting never compounds.
ORIG = Path(__file__).resolve().parent / 'icon_sources'


def icons():
    ORIG.mkdir(exist_ok=True)
    for f in ITEM.glob('*.png'):
        part = next((p for p in VANILLA_BOX if f.stem.endswith('_' + p)), None)
        if part is None or f.stem.startswith('socket_'):
            continue
        # A drawing that overflows vanilla's box is a fresh one from sprites.py: keep it as the source.
        box, (bx0, by0, bx1, by1) = Image.open(f).getchannel('A').getbbox(), VANILLA_BOX[part]
        if box and (box[0] < bx0 or box[1] < by0 or box[2] > bx1 or box[3] > by1):
            (ORIG / f.name).write_bytes(f.read_bytes())
    if not JAR.is_file():
        print('regalia: client jar missing, icons left as drawn by sprites.py'); return
    for s in SETS_ALL:
        for part in ['blade'] + PIECES:
            # Blades are redrawn on vanilla's sword; armour keeps the unique drawing from
            # sprites.py, only fitted into vanilla's footprint for that piece.
            ims = [blade_icon(s, t) if part == 'blade' else (fit_boots if part == 'boots' else lambda im: fit_icon(im, part))(Image.open(ORIG / f'{TIERS[t]}{s}_{part}.png' if (ORIG / f'{TIERS[t]}{s}_{part}.png').is_file() else ITEM / f'{TIERS[t]}{s}_{part}.png').convert('RGBA')) for t in range(5)]
            for t, im in enumerate(ims): im.save(ITEM / f'{TIERS[t]}{s}_{part}.png')
            for i, (x, y) in enumerate(socket_spots(ims)):
                m = Image.new('RGBA', (16, 16))
                m.putpixel((x, y), (255, 255, 255, 255)); m.putpixel((x + 1, y), (190, 190, 190, 255)); m.putpixel((x, y + 1), (150, 150, 150, 255))
                m.save(ITEM / f'socket_{s}_{part}_{i}.png')
    print('regalia: 300 icons redrawn on vanilla footprints')


def gear_sheet():
    """docs/gallery/gear-0.3.png: per set, each piece as vanilla iron, diamond, netherite, then the five tiers, at 6x and 1x."""
    S, gap = 6, 4
    parts = ['blade'] + PIECES
    van = {'blade': 'sword', 'helmet': 'helmet', 'chestplate': 'chestplate', 'leggings': 'leggings', 'boots': 'boots'}
    cols = len(parts) * 8
    W = 90 + cols * (16 * S + gap) + 20 + len(parts) * 8 * 18
    out = Image.new('RGBA', (W, 24 + len(SETS_ALL) * (16 * S + 10)), (139, 139, 139, 255))
    d = ImageDraw.Draw(out)
    f = ImageFont.load_default(size=12)
    for k, p in enumerate(parts):
        d.text((90 + k * 8 * (16 * S + gap), 4), p + ':  iron  diamond  netherite | Init  Adept  Asc  Exal  Eter', fill=(20, 20, 20, 255), font=f)
    for r, s in enumerate(SETS_ALL):
        y = 24 + r * (16 * S + 10)
        d.text((6, y + 40), s, fill=(20, 20, 20, 255), font=f)
        x, small = 90, 90 + cols * (16 * S + gap) + 20
        for p in parts:
            ims = [vanilla(m + '_' + van[p]) for m in ('iron', 'diamond', 'netherite')] + \
                  [Image.open(ITEM / f'{TIERS[t]}{s}_{p}.png').convert('RGBA') for t in range(5)]
            for im in ims:
                out.alpha_composite(im.resize((16 * S, 16 * S), Image.NEAREST), (x, y)); x += 16 * S + gap
                out.alpha_composite(im, (small, y + 40)); small += 18
            x += 0
    out.convert('RGB').save(ROOT / 'docs/gallery/gear-0.3.png')
    print('gear sheet written')


if __name__ == '__main__':
    if '--review' in sys.argv:
        k = sys.argv.index('--review')
        review(sys.argv[k + 1], sys.argv[k + 2:] or SETS_ALL)
    elif '--gallery' in sys.argv:
        gallery()
        gear_sheet()
    else:
        main(sys.argv[1:])
