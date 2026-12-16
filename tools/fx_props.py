"""3D props for boss attacks: bone lances, falling blades, claw slashes, sigils, orbs, pillars and shock rings.

    python tools/fx_props.py

Each prop is a small rig (one or two bones, a few cuboids) plus a hand-shaded 256x256 texture and a glow layer,
written as rigs/fx_<shape>_<palette>.json and textures/entity/fx_<shape>_<palette>[_glow].png. The game animates
them by code (rise, fall, spin, expand, fade in FxRenderer), so they need no clips except the idle spin of a
sigil's inner disc. Five palettes cover the ten bosses: crimson, azure, gold, ember and violet.
"""
import json
import math
import random
from pathlib import Path

from PIL import Image

A = Path(__file__).resolve().parent.parent / 'src/main/resources/assets/noctis'

# dark, mid, light, glow
PALETTES = {
    'crimson': ('2a0610', '6a1220', 'b02a3c', 'ff4a5a'),
    'azure': ('0e2036', '2a5a86', '7ac0ec', 'd8f4ff'),
    'gold': ('3a2608', '8a6420', 'e0b848', 'fff2b0'),
    'ember': ('2a0e06', '8a2c0c', 'e8701c', 'ffd070'),
    'violet': ('160a2a', '4a2a8a', '9a6aea', 'e4d0ff'),
}


def hexc(h): return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Sheet:
    """A 256x256 texture with shelf-packed cuboid unwraps and its glow twin."""

    def __init__(self, pal, seed):
        self.pal = [hexc(c) for c in pal]
        self.img = Image.new('RGBA', (256, 256), (0, 0, 0, 0))
        self.glow = Image.new('RGBA', (256, 256), (0, 0, 0, 0))
        self.x = self.y = self.row = 0
        self.rng = random.Random(seed)

    def alloc(self, w, h, d):
        W, H = 2 * (w + d), h + d
        if self.x + W > 256:
            self.x, self.y, self.row = 0, self.y + self.row, 0
        u, v = self.x, self.y
        self.x += W
        self.row = max(self.row, H)
        return u, v

    def ramp(self, t):
        """t in 0..1 over dark -> mid -> light."""
        d, m, l, _ = self.pal
        return mix(d, m, t * 2) if t < .5 else mix(m, l, (t - .5) * 2)

    def face(self, x0, y0, w, h, light, grain=.12, glow=False, alpha=255, edge=True, vertical=False):
        px, gx = self.img.load(), self.glow.load()
        for j in range(h):
            for i in range(w):
                t = light + (self.rng.random() - .5) * grain * 2
                if edge and (i == 0 or j == 0 or i == w - 1 or j == h - 1): t -= .22
                if edge and (i == 1 or j == 1) and w > 3 and h > 3: t += .1
                if vertical: t += (j / max(1, h - 1) - .5) * .25
                c = self.ramp(max(0, min(1, t)))
                px[x0 + i, y0 + j] = c + (alpha,)
                if glow: gx[x0 + i, y0 + j] = hexc(self.pal_glow()) + (255,)

    def pal_glow(self): return '%02x%02x%02x' % self.pal[3]

    def box(self, w, h, d, light=.55, glow_face=None, grain=.12, vertical=True, alpha=255):
        """Paint a cuboid's six faces; returns its (u, v). Faces are lit top > front/back > sides > bottom."""
        u, v = self.alloc(w, h, d)
        faces = {'top': (u + d, v, w, d, light + .18), 'bottom': (u + d + w, v, w, d, light - .3),
                 'left': (u, v + d, d, h, light - .08), 'front': (u + d, v + d, w, h, light + .05),
                 'right': (u + d + w, v + d, d, h, light - .14), 'back': (u + 2 * d + w, v + d, w, h, light - .2)}
        for name, (x, y, fw, fh, lt) in faces.items():
            self.face(x, y, fw, fh, lt, grain=grain, vertical=vertical and name in ('left', 'front', 'right', 'back'), alpha=alpha,
                      glow=glow_face == name)
        return u, v

    def glow_box(self, w, h, d, **o):
        """A fully luminous cuboid (an orb core, a blade's edge)."""
        u, v = self.box(w, h, d, light=.9, grain=.05, **o)
        gx = self.glow.load()
        for j in range(h + d):
            for i in range(2 * (w + d)):
                if self.img.getpixel((u + i, v + j))[3]: gx[u + i, v + j] = hexc(self.pal_glow()) + (255,)
        return u, v

    def clear(self, u, v, w, h, d, keep=('top',)):
        """Make a cuboid's unused faces transparent so only the painted ones show (flat decals)."""
        px, gx = self.img.load(), self.glow.load()
        faces = {'top': (u + d, v, w, d), 'bottom': (u + d + w, v, w, d), 'left': (u, v + d, d, h), 'front': (u + d, v + d, w, h),
                 'right': (u + d + w, v + d, d, h), 'back': (u + 2 * d + w, v + d, w, h)}
        for name, (x, y, fw, fh) in faces.items():
            if name in keep: continue
            for j in range(fh):
                for i in range(fw):
                    px[x + i, y + j] = (0, 0, 0, 0)
                    gx[x + i, y + j] = (0, 0, 0, 0)


def part(name, parent, pivot, boxes, tracks=None):
    return dict(name=name, parent=parent, pivot=pivot, boxes=boxes), tracks or []


def cube(u, v, x, y, z, w, h, d): return [u, v, x, y, z, w, h, d]


def lance(s):
    """A bone lance: a cracked rock base, a fluted shaft that narrows to a spear tip, barbs and a glowing seam."""
    b = []
    for (w, h, d, x, y, z, gl) in [(10, 4, 10, -5, -4, -5, 0), (8, 3, 8, -4, -7, -4, 0), (6, 9, 6, -3, -16, -3, 0), (4, 9, 4, -2, -25, -2, 0),
                                   (2, 8, 2, -1, -33, -1, 1), (2, 6, 2, -6, -11, -1, 0), (2, 6, 2, 4, -11, -1, 0), (2, 6, 2, -1, -11, -6, 0),
                                   (2, 6, 2, -1, -11, 4, 0), (2, 3, 2, -6, -14, -1, 0), (2, 3, 2, 4, -14, -1, 0)]:
        u, v = s.glow_box(w, h, d) if gl else s.box(w, h, d, light=.5 + (-y) * .006)
        b.append(cube(u, v, x, y, z, w, h, d))
    u, v = s.glow_box(1, 22, 1)
    b.append(cube(u, v, -.5, -29, -3.2, 1, 22, 1))
    return [part('fx', 'root', [0, 24, 0], b)]


def blade(s):
    """A great sword driven point-down: broad blade with a glowing fuller, a winged guard, a wrapped grip."""
    b = []
    for (w, h, d, x, y, z, kind) in [(2, 3, 1, -1, -3, -.5, 0), (4, 6, 1, -2, -9, -.5, 0), (6, 8, 1.5, -3, -17, -.75, 0), (12, 3, 3, -6, -20, -1.5, 0),
                                     (3, 3, 3, -9, -21, -1.5, 0), (3, 3, 3, 6, -21, -1.5, 0), (3, 8, 3, -1.5, -28, -1.5, 0), (5, 4, 5, -2.5, -32, -2.5, 0)]:
        u, v = s.box(int(math.ceil(w)), int(math.ceil(h)), int(math.ceil(d)), light=.55 if h > 5 else .45)
        b.append(cube(u, v, x, y, z, w, h, d))
    u, v = s.glow_box(1, 14, 1)
    b.append(cube(u, v, -.5, -17, -1.3, 1, 14, 1))
    u, v = s.glow_box(2, 2, 2)
    b.append(cube(u, v, -1, -31.5, -1, 2, 2, 2))
    return [part('fx', 'root', [0, 24, 0], b)]


def claw(s):
    """Three claw slashes: tapering curved-looking strips (stepped), bright at the edge."""
    b = []
    for k, x in enumerate((-9, 0, 9)):
        off = (1, 0, -1)[k] * 0
        for (w, h, d, y, dx) in [(2, 6, 1, -6, 0), (3, 8, 1, -14, 1), (3, 8, 1, -22, 2), (2, 7, 1, -29, 3), (1, 5, 1, -34, 4)]:
            u, v = s.glow_box(w, h, d) if h == 5 else s.box(w, h, d, light=.7)
            b.append(cube(u, v, x + dx - w / 2, y, -.5, w, h, d))
    return [part('fx', 'root', [0, 24, 0], b)]


def sigil(s):
    """A ritual circle: an outer ring with tick marks, an inner counter-rotating star. Transparent but for the lines."""
    parts = []
    u, v = s.alloc(32, 1, 32)
    px, gx = s.img.load(), s.glow.load()
    cx = cy = 15.5
    for j in range(32):
        for i in range(32):
            x, y = i - cx, j - cy
            r = math.hypot(x, y)
            a = math.atan2(y, x)
            hit = 0
            if 14.2 <= r <= 15.8: hit = 2
            elif 12.4 <= r <= 13.2: hit = 1
            elif 13.2 < r < 14.2 and int((a + math.pi) / (2 * math.pi) * 24 + .5) % 2 == 0 and r > 13.6: hit = 1
            if hit:
                px[u + 32 + i, v + j] = s.ramp(.78 if hit == 2 else .55) + (255,)
                gx[u + 32 + i, v + j] = hexc(s.pal_glow()) + (200 if hit == 2 else 150,)
    s.clear(u, v, 32, 1, 32, keep=('top',))
    parts.append(part('outer', 'root', [0, 23, 0], [cube(u, v, -16, 0, -16, 32, 1, 32)]))
    u2, v2 = s.alloc(24, 1, 24)
    c2 = 11.5
    pts = [(math.cos(-math.pi / 2 + k * 4 * math.pi / 5) * 10.6, math.sin(-math.pi / 2 + k * 4 * math.pi / 5) * 10.6) for k in range(5)]
    for j in range(24):
        for i in range(24):
            x, y = i - c2, j - c2
            r = math.hypot(x, y)
            on = abs(r - 11) < .8
            for k in range(5):
                (x1, y1), (x2, y2) = pts[k], pts[(k + 1) % 5]
                dx, dy = x2 - x1, y2 - y1
                t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy)))
                if math.hypot(x - (x1 + dx * t), y - (y1 + dy * t)) < .75: on = True
            if on:
                px[u2 + 24 + i, v2 + j] = s.ramp(.9) + (255,)
                gx[u2 + 24 + i, v2 + j] = hexc(s.pal_glow()) + (230,)
    s.clear(u2, v2, 24, 1, 24, keep=('top',))
    spin = [dict(bone='inner', clip='idle', duration=4.0, keys=[[0, 0, 0, 0], [1.0, 0, -90, 0], [2.0, 0, -180, 0], [3.0, 0, -270, 0], [4.0, 0, -360, 0]])]
    parts.append(part('inner', 'root', [0, 22.7, 0], [cube(u2, v2, -12, 0, -12, 24, 1, 24)], spin))
    return parts


def ring(s):
    """A thin shock ring, scaled outward by the game."""
    u, v = s.alloc(32, 1, 32)
    px, gx = s.img.load(), s.glow.load()
    cx = 15.5
    for j in range(32):
        for i in range(32):
            r = math.hypot(i - cx, j - cx)
            if 13.6 <= r <= 15.9:
                t = .95 - (15.9 - r) * .09
                px[u + 32 + i, v + j] = s.ramp(max(.4, t)) + (255,)
                gx[u + 32 + i, v + j] = hexc(s.pal_glow()) + (255 if r > 14.6 else 170,)
    s.clear(u, v, 32, 1, 32, keep=('top',))
    return [part('fx', 'root', [0, 23.5, 0], [cube(u, v, -16, 0, -16, 32, 1, 32)])]


def orb(s):
    """A star-orb: a bright core in a cage of crossed spikes."""
    b = []
    u, v = s.glow_box(6, 6, 6)
    b.append(cube(u, v, -3, -3, -3, 6, 6, 6))
    for (w, h, d) in [(2, 2, 16), (2, 16, 2), (16, 2, 2)]:
        u, v = s.box(w, h, d, light=.7)
        b.append(cube(u, v, -w / 2, -h / 2, -d / 2, w, h, d))
    for (w, h, d, x, y, z) in [(3, 3, 3, -9, -1.5, -1.5), (3, 3, 3, 6, -1.5, -1.5), (3, 3, 3, -1.5, -9, -1.5), (3, 3, 3, -1.5, 6, -1.5)]:
        u, v = s.glow_box(w, h, d)
        b.append(cube(u, v, x, y, z, w, h, d))
    return [part('fx', 'root', [0, 12, 0], b)]


def pillar(s):
    """A column of light: a pale core wrapped in a ringed shell, set on a flared base."""
    b = []
    u, v = s.glow_box(4, 44, 4)
    b.append(cube(u, v, -2, -44, -2, 4, 44, 4))
    for k, (w, h) in enumerate([(8, 6), (10, 5), (12, 4)]):
        u, v = s.box(w, h, w, light=.6)
        b.append(cube(u, v, -w / 2, -h - k * 3 + (k - 1) * 1, -w / 2, w, h, w))
    for y in (-14, -26, -38):
        u, v = s.box(8, 2, 8, light=.75)
        b.append(cube(u, v, -4, y, -4, 8, 2, 8))
    return [part('fx', 'root', [0, 24, 0], b)]


SHAPES = {'lance': lance, 'blade': blade, 'claw': claw, 'sigil': sigil, 'ring': ring, 'orb': orb, 'pillar': pillar}


def main():
    for pal, colors in PALETTES.items():
        for name, fn in SHAPES.items():
            s = Sheet(colors, hash((pal, name)) & 0xffff)
            made = fn(s)
            parts = [p for p, _ in made]
            tracks = [t for _, ts in made for t in ts]
            rid = f'fx_{name}_{pal}'
            (A / 'rigs' / f'{rid}.json').write_text(json.dumps(dict(parts=parts, tracks=tracks)))
            s.img.save(A / 'textures/entity' / f'{rid}.png')
            s.glow.save(A / 'textures/entity' / f'{rid}_glow.png')
    print('fx props:', len(PALETTES) * len(SHAPES))


if __name__ == '__main__':
    main()
