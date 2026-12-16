"""Shared kit for the per-bloodline art props (rigs/afx_<line>_<name>.json, textures/entity/afx_<line>_<name>[_glow].png).

A bloodline art is dressed with props of its own bloodline's visual language (docs/ART_FX.md). Each prop is one small rig
authored in tools/art_fx_<group>.py with the machinery of tools/boss_props.py (Mk polygon masks, Spr shaded sprites, Mat
cuboid painters, Rig with nested rotation-only bones and `idle` loops). Nothing here is shared between bloodlines at the
texture level: every prop has its own silhouette and its own palette baked in.

ORIENTATION CONVENTION (the Java side, ArtFx.java, relies on it; the rig space is the one of boss_props.Rig: x/z in pixels,
`up` is the height above the feet, 16 px = 1 block, the model front looks toward -z):

  kind 'stand'   rises from the ground: feet on up=0, centred on x=z=0, the tall axis is `up`.  (erupt, drop, grow, orbit)
  kind 'fly'     a projectile: lies along the z axis with its TIP toward -z, centred on x=0, up=6 (a block-high body).
  kind 'sweep'   a slash: a crescent in the x/up plane (normal along z), centred on x=0, up=14, opening downwards (the two
                 ends lower than the middle); the game rolls it and reveals it as a swing.
  kind 'ground'  a flat disc or glyph lying on up=0, centred on x=z=0, 48 px (3 blocks) across at most; the game scales it.

Every prop must be real geometry (several cuboids or extruded plates with a silhouette), hand shaded with few tones, and
may carry a glow layer. Keep it under about 40 cuboids. Do not use random noise: texture details are deterministic.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from boss_props import (A, FACE_LV, Mat, Mk, Rig, Spr, Tex, blot, blur, chain, clampi, combo, dist_in, erode, fixed, hsh,  # noqa: E402,F401
                        line_px, ramp, spin, sway)

LINES = ['vesper', 'strigoi', 'lilin', 'draugr', 'frost', 'moonhowl', 'bloodmaw', 'thornhide', 'dawn', 'gunwarden', 'arcanum', 'nightblade', 'bjorn',
         'pact_vampire', 'pact_werewolf', 'pact_hunter']   # the last three: props of the 36 common arts, 15 innate powers and the forms (docs/ART_FX.md)

PROPS = {}   # 'vesper_scythe_arc' -> builder function returning an ARig


class ARig(Rig):
    """A boss_props.Rig that saves as afx_<line>_<name>."""

    def __init__(s, line, name, kind='stand'):
        super().__init__(f'{line}_{name}')
        s.line, s.short, s.kind = line, name, kind

    def save(s):
        rid = f'afx_{s.name}'
        (A / 'rigs' / f'{rid}.json').write_text(json.dumps(s.rig()))
        im, gl = s.textures()
        im.save(A / 'textures/entity' / f'{rid}.png')
        gl.save(A / 'textures/entity' / f'{rid}_glow.png')


def prop(line, name, kind='stand'):
    """Registers a builder: the function receives a fresh ARig and returns it (or None to keep the one it was given)."""
    def deco(fn):
        PROPS[f'{line}_{name}'] = (line, name, kind, fn)
        return fn
    return deco


def build(key):
    line, name, kind, fn = PROPS[key]
    r = ARig(line, name, kind)
    out = fn(r)
    return out if out is not None else r


def measure(r):
    """Width x height x depth in blocks, from orthographic renders at several turns and idle phases."""
    import forms as F
    rig = r.rig()
    tex, glow = r.textures()
    wmax = hmax = 0
    for yaw in (0, 45, 90, 135):
        for u in (0, .25, .5, .75):
            im = F.render(rig, tex, F.pose(rig, None, u), yaw=yaw, pitch=0, S=4, size=(90, 90), ground=70)
            bb = im.getbbox()
            if bb:
                wmax, hmax = max(wmax, (bb[2] - bb[0]) / 4), max(hmax, (bb[3] - bb[1]) / 4)
    return wmax / 16, hmax / 16


def sheet(path, rigs, title='', cols=4):
    """Contact sheet: for every prop two big views (three-quarter and from above) and a 1x row beside a vanilla player."""
    import forms as F
    from PIL import ImageFont
    S, SIZE, GROUND = 5, (64, 62), 52
    font = ImageFont.load_default(size=20)
    small_font = ImageFont.load_default(size=13)
    tiles = []
    for key, r in rigs.items():
        rig = r.rig()
        tex, glow = r.textures()
        views = []
        for (yaw, pitch, u) in ((-32, 12, 0.), (-32, 12, .5), (24, 42, .25)):
            im = F.render(rig, tex, F.pose(rig, None, u), yaw=yaw, pitch=pitch, S=S, glow=glow, size=SIZE, ground=GROUND)
            bg = Image.new('RGBA', im.size, (116, 116, 124, 255))
            bg.alpha_composite(im)
            views.append(bg)
        w = sum(v.width for v in views)
        tile = Image.new('RGBA', (w, views[0].height), (116, 116, 124, 255))
        x = 0
        for v in views:
            tile.paste(v, (x, 0))
            x += v.width
        ImageDraw.Draw(tile).text((8, 4), key, fill=(255, 255, 255, 255), font=font)
        tiles.append(tile)
    rows = [tiles[i:i + (cols - 1 if cols > 1 else 1)] for i in range(0, len(tiles), max(1, cols - 1))]
    W = max(sum(t.width + 6 for t in row) for row in rows)
    H = sum(row[0].height + 6 for row in rows)
    # the 1x row against the player
    sm = []
    steve = F.render(F.STEVE, F.STEVE_TEX, {}, yaw=-32, pitch=12, S=1, size=(44, 46), ground=40, k=.9375)
    cell = Image.new('RGBA', (44, 46), (139, 139, 139, 255))
    cell.alpha_composite(steve)
    sm.append(cell)
    for key, r in rigs.items():
        rig = r.rig()
        tex, glow = r.textures()
        im = F.render(rig, tex, F.pose(rig, None, 0.), yaw=-32, pitch=12, S=1, glow=glow, size=(44, 46), ground=40)
        cell = Image.new('RGBA', (44, 46), (139, 139, 139, 255))
        cell.alpha_composite(im)
        sm.append(cell)
    rw = sum(c.width + 4 for c in sm)
    row = Image.new('RGBA', (rw, 46), (139, 139, 139, 255))
    x = 0
    for c in sm:
        row.paste(c, (x, 0))
        x += c.width + 4
    big = row.resize((row.width * 3, row.height * 3), Image.NEAREST)
    out = Image.new('RGBA', (max(W, big.width + 12), H + big.height + 14), (24, 22, 28, 255))
    y = 0
    for rw_ in rows:
        x = 0
        for t in rw_:
            out.paste(t, (x, y))
            x += t.width + 6
        y += rw_[0].height + 6
    out.paste(big, (6, y + 4))
    d = ImageDraw.Draw(out)
    if title:
        d.text((out.width - 8 - len(title) * 11, 4), title, fill=(255, 220, 160, 255), font=font)
    out.save(path)
    return out.size
