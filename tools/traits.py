"""Bloodline traits worn by the player even when not transformed: ears, tails, horns, a halo,
goggles or a mask, and eyes that glow in the bloodline's colour.

Writes `rigs/trait_<line>.json`, `textures/entity/trait_<line>.png` and `trait_<line>_glow.png`
for every bloodline in palette.LINES (twelve in 0.3, thirteen with Bjornheim Hold). The rig has the player's own part names: `head` (with child bones
`ears`, `eyes` and `face`) and `body` (with a child bone `tail` that the renderer sways); boxes use
the vanilla ModelPart box format. Dressing.java draws them over the player; the ears and eyes hide
under a helmet. Colours come from tools/palette.py.
"""
import json
import math
import random
from pathlib import Path
from PIL import Image

import palette

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / 'src/main/resources/assets/noctis'
LINES = list(palette.LINES)

FUR = {  # outer, tip, inner ear
    'frost': ('#dfe9f2', '#6fb8e8', '#9fd0ee'),
    'moonhowl': ('#b8bfd0', '#f0f0ff', '#d8def0'),
    'bloodmaw': ('#8a4a22', '#3a2010', '#d09070'),
    'thornhide': ('#6a5a3a', '#4f9a2e', '#a08a58'),
}
BEAR = {'bjorn': ('#6f5236', '#4d3824', '#c8a574')}   # outer, dark rim, inner ear
import zlib
SIZE = 256


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Atlas:
    """Packs box UV layouts into a texture and paints every cube a flat colour with grain."""

    def __init__(self, seed):
        self.base = Image.new('RGBA', (SIZE, SIZE))
        self.glow = Image.new('RGBA', (SIZE, SIZE))
        self.x = self.y = self.row = 0
        self.rnd = random.Random(seed)

    def place(self, w, h, d):
        W, H = math.ceil(2 * (w + d)), math.ceil(h + d)
        if self.x + W > SIZE:
            self.x, self.y, self.row = 0, self.y + self.row, 0
        u, v = self.x, self.y
        self.x += W
        self.row = max(self.row, H)
        return u, v, W, H

    def paint(self, im, u, v, w, h, d, color, grain=.07):
        """Faces of the vanilla box layout: top and bottom, left, front, right, back."""
        regions = {'top': (u + d, v, w, d, 1.18), 'bottom': (u + d + w, v, w, d, .62), 'left': (u, v + d, d, h, .86),
                   'front': (u + d, v + d, w, h, 1.0), 'right': (u + d + w, v + d, d, h, .78), 'back': (u + 2 * d + w, v + d, w, h, .9)}
        px = im.load()
        for x0, y0, rw, rh, k in regions.values():
            for yy in range(math.floor(y0), math.ceil(y0 + rh)):
                for xx in range(math.floor(x0), math.ceil(x0 + rw)):
                    if 0 <= xx < SIZE and 0 <= yy < SIZE:
                        g = 1 + self.rnd.uniform(-grain, grain)
                        px[xx, yy] = tuple(max(0, min(255, round(c * k * g))) for c in color) + (255,)


class Part:
    def __init__(self, name, parent, pivot):
        self.name, self.parent, self.pivot, self.boxes = name, parent, pivot, []


def build(line):
    p = palette.LINES[line]
    atlas = Atlas(zlib.crc32(line.encode()) & 0xffff)
    parts = [Part('head', 'root', [0, 0, 0]), Part('ears', 'head', [0, 0, 0]), Part('eyes', 'head', [0, 0, 0]), Part('face', 'head', [0, 0, 0]),
             Part('body', 'root', [0, 0, 0]), Part('tail', 'body', [0, 9.5, 2.0])]
    by = {q.name: q for q in parts}
    light = rgb(p['light'])
    dom, second, acc = rgb(p['dominant']), rgb(p['second']), rgb(p['accent'])

    def cube(part, x, y, z, w, h, d, color, glow=False, grain=.07):
        u, v, W, H = atlas.place(w, h, d)
        atlas.paint(atlas.base, u, v, w, h, d, color, grain)
        if glow:
            atlas.paint(atlas.glow, u, v, w, h, d, color, 0)
        by[part].boxes.append([u, v, round(x, 3), round(y, 3), round(z, 3), w, h, d])

    # ---- eyes: one glowing pixel each, in front of the face, in the bloodline's light colour
    for x in (-2.0, 1.0):
        cube('eyes', x, -4.0, -4.04, 1, 1, .02, light, True, 0)
    kind = 'wolf' if line in FUR else 'bear' if line in BEAR else 'vampire' if line in ('vesper', 'strigoi', 'lilin', 'draugr') else 'hunter'
    if kind == 'wolf':
        outer, tip, inner = (rgb(c) for c in FUR[line])
        for s in (-1, 1):
            x0 = 1.0 if s > 0 else -4.0
            cube('ears', x0, -10.4, -2.8, 3, 2.4, 1.6, outer)
            cube('ears', x0 + .5, -12.8, -2.5, 2, 2.4, 1.0, outer)
            cube('ears', x0 + 1.0, -13.4, -2.3, 1, 1, .6, tip)
            cube('ears', x0 + .6, -10.0, -3.0, 1.8, 1.6, .3, inner)             # the inner ear, facing forward
        length = {'frost': 4, 'moonhowl': 4, 'bloodmaw': 3, 'thornhide': 4}[line]
        thick = {'frost': 3.6, 'moonhowl': 2.2, 'bloodmaw': 3.0, 'thornhide': 2.6}[line]
        for i in range(length):
            w = thick * (1 - .08 * i) if i < length - 1 else thick * .7
            col = tip if i == length - 1 else mix(outer, tip, .12 * i) if line != 'moonhowl' else outer
            cube('tail', -w / 2, -w / 2 + .5 * i, 3.0 * i, w, w, 3.0, col, False, .1)
        if line == 'thornhide':
            for i in range(2):
                cube('tail', -.5, -2.4, 1.2 + i * 3, 1, 1.4, 1.4, tip, False, .05)    # leaves along the tail
    elif kind == 'bear':
        outer, rim, inner = (rgb(c) for c in BEAR[line])
        hair, hairl, hairs = rgb('#93673a'), rgb('#b58a4c'), rgb('#6e4a26')
        for s in (-1, 1):
            x0 = 1.2 if s > 0 else -4.8
            cube('ears', x0, -10.6, -2.6, 3.6, 3.0, 2.0, outer)                       # a round ear: a block, a rim and a pale inner
            cube('ears', x0 + .4, -11.1, -2.4, 2.8, .6, 1.6, rim)
            cube('ears', x0 + .8, -10.2, -2.9, 2.0, 1.8, .4, inner)
        # the braided beard: a full beard under the nose, a moustache band, two braids tied with bronze
        cube('face', -3.7, -2.5, -4.95, 7.4, 2.6, 1.0, hair)
        cube('face', -2.7, -0.2, -4.95, 5.4, 1.6, 1.0, hairs)
        cube('face', -2.4, -2.9, -5.0, 4.8, .8, .9, hairl)
        for s in (-1, 1):
            x0 = 0.7 if s > 0 else -1.9
            for q in range(3):
                cube('face', x0, 1.2 + 1.3 * q, -4.85, 1.2, 1.3, 1.2, hairl if q % 2 else hair)
            cube('face', x0 - .2, 4.8, -4.95, 1.6, .7, 1.4, acc)
    elif kind == 'vampire':
        ear = mix(second, acc, .25) if line != 'strigoi' else mix(second, (120, 130, 90), .4)
        trim = acc if line != 'strigoi' else mix(light, (40, 40, 40), .3)
        for s in (-1, 1):
            x0 = 4.0 if s > 0 else -4.0 - (2.0 if line != 'strigoi' else 2.0)
            if line == 'strigoi':
                # long bat ears, up and out
                cube('ears', (3.0 if s > 0 else -4.6), -11.5, -1.2, 1.6, 3.8, 1.2, ear)
                cube('ears', (3.4 if s > 0 else -5.0), -15.2, -1.0, 1.2, 3.8, .9, ear)
                cube('ears', (3.8 if s > 0 else -5.0), -16.2, -0.9, .6, 1.2, .6, trim)
            else:
                cube('ears', (4.0 if s > 0 else -5.8), -5.6, -.8, 1.8, 2.2, 1.0, ear)
                cube('ears', (5.4 if s > 0 else -6.6), -6.8, -.6, 1.2, 1.6, .7, ear)
                cube('ears', (6.0 if s > 0 else -7.0), -7.6, -.5, 1.0, 1.0, .5, trim)
        if line == 'lilin':
            for s in (-1, 1):
                x0 = 1.5 if s > 0 else -3.0
                cube('ears', x0, -10.0, -2.4, 1.5, 2.0, 1.5, mix(second, dom, .3))
                cube('ears', x0 + (.5 if s > 0 else -.3), -12.4, -2.2, 1.2, 2.6, 1.2, dom)
                cube('ears', x0 + (1.0 if s > 0 else -.6), -13.6, -2.0, .7, 1.4, .8, light, True)
        if line == 'draugr':
            for s in (-1, 1):
                x0 = 4.0 if s > 0 else -5.6
                cube('ears', x0, -8.2, -1.0, 1.6, 1.6, 1.6, (214, 204, 186))
                cube('ears', x0 + (.9 if s > 0 else -.9), -10.0, -2.2, 1.4, 1.8, 1.4, (200, 188, 168))
                cube('ears', x0 + (1.6 if s > 0 else -1.6), -11.2, -3.2, 1.0, 1.4, 1.0, (176, 164, 144))
        for x in (-1.6, .8):                                                       # fangs, just below the mouth
            cube('face', x, -1.5, -4.14, .8, 1.2, .3, (240, 236, 224), False, .02)
    else:
        if line == 'dawn':                                                         # a halo of light
            for (x, z, w, d) in ((-3.6, -3.6, 7.2, .8), (-3.6, 2.8, 7.2, .8), (-3.6, -2.8, .8, 5.6), (2.8, -2.8, .8, 5.6)):
                cube('ears', x, -14.5, z, w, .5, d, light, True, 0)
        elif line == 'gunwarden':                                                  # goggles pushed up on the forehead
            cube('face', -4.35, -7.6, -4.35, 8.7, 1.2, 8.7, mix(second, (90, 60, 30), .6))
            for s in (-1, 1):
                x0 = 0.4 if s > 0 else -3.4
                cube('face', x0, -8.8, -5.0, 3, 2.8, 1.2, mix(acc, (30, 24, 20), .45))
                cube('face', x0 + .5, -8.3, -5.3, 2, 1.8, .4, mix(light, (255, 255, 255), .25), True, 0)
        elif line == 'arcanum':                                                    # a diadem with a third-eye gem
            cube('face', -4.25, -7.4, -4.25, 8.5, .8, 8.5, acc)
            cube('face', -.7, -8.2, -4.7, 1.4, 1.6, .6, light, True, 0)
            cube('face', -.3, -9.0, -4.5, .6, .8, .4, light, True, 0)
        elif line == 'nightblade':                                                 # a cloth mask over the lower face and a hood tail
            cube('face', -4.3, -3.6, -4.3, 8.6, 3.6, 8.6, mix(second, (40, 40, 80), .5), False, .05)
            cube('face', -4.4, -3.7, -4.4, 8.8, .5, 8.8, dom)
            cube('face', -.8, -4.0, 4.2, 1.6, 3.0, 2.0, mix(second, (40, 40, 80), .5))
    return parts, atlas


def write(line):
    parts, atlas = build(line)
    rig = {'parts': [{'name': q.name, 'parent': q.parent, 'pivot': q.pivot, 'boxes': q.boxes} for q in parts],
           'tracks': [{'bone': 'head', 'clip': c, 'duration': 1, 'keys': [[0, 0.0, 0.0, 0.0]]} for c in ('idle', 'walk', 'strike', 'awaken')]}
    (A / 'rigs' / f'trait_{line}.json').write_text(json.dumps(rig), encoding='utf-8')
    atlas.base.save(A / 'textures/entity' / f'trait_{line}.png')
    atlas.glow.save(A / 'textures/entity' / f'trait_{line}_glow.png')
    return sum(len(q.boxes) for q in parts)


def main():
    import sys
    only = sys.argv[1:] or LINES   # name lines to leave the others' files untouched
    n = [write(line) for line in only]
    print('traits written:', len(only), 'bloodlines,', sum(n), 'boxes')


if __name__ == '__main__':
    main()
