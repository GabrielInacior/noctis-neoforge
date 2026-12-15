"""Gehena ground pass: soils, sands, snow, ice, deep rock, spire rock, crystal blocks, flesh and bone,
gore dressing, luminous plants, stalagmites and abyssal ores (br.noctis.Flora, arrays SODS .. DEEP_ORES).

Run from the repository root after tools/flora.py:  python tools/gehena_ground.py [--review DIR]
Writes block textures (+ labPBR _s maps, .mcmeta animations, full-bright _glow overlays), blockstates,
block and item models, item definitions, loot tables, a few shapeless recipes, block and item tags
(read-merge-write) and English names (read-modify-write, only new keys). Idempotent. With --review it
writes contact sheets (8x beside the vanilla block each one replaces, tiled 4x4 at 1x and 2x) into DIR
and docs/gallery/gehena-blocks-0.3.png.

Technique (same as vanilla terrain): every tile is drawn on a 6-step ramp, light from the top left,
built from wrapped clumps (Voronoi cells) and wrapped value noise so it tiles seamlessly, then
despeckled so no lone pixels fight their neighbours. Soils are 2-4 px clumps with a few pebbles,
sands are low-contrast grain, snow and ice carry diagonal streaks, rock carries cleavage and bevels,
flesh is bulged cells with wet speculars and veins, bone is ivory with lit left edges.
"""
import io
import json
import math
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import flora as F  # noqa: E402  (helpers, ramps, output functions; its main() does not run on import)

ROOT, A, D, N = F.ROOT, F.A, F.D, F.N
arr = F.arr
SODS, LOAMS, SANDS, FROST, ROCKS = arr('SODS'), arr('LOAMS'), arr('SANDS'), arr('FROST'), arr('ROCKS')
CRYSTAL_BLOCKS, FLESH, GORE_PLANTS, GORE_VINES = arr('CRYSTAL_BLOCKS'), arr('FLESH'), arr('GORE_PLANTS'), arr('GORE_VINES')
GORE_CLUSTERS, CARPETS, GLOW_PLANTS, STALAGMITES = arr('GORE_CLUSTERS'), arr('CARPETS'), arr('GLOW_PLANTS'), arr('STALAGMITES')
DEEP_ORES, DEEP_ORE_DROPS = arr('DEEP_ORES'), arr('DEEP_ORE_DROPS')
put_px, ramp_rgb, lerp_hex, no = F.put_px, F.ramp_rgb, F.lerp_hex, F.no

# ==================================================================== ramps (0 darkest .. 5 highlight)
RAMP = {
    # sods (turf tops) and the loams beneath them
    'thorn_sod': ['#2a0610', '#470b1b', '#681328', '#8a1e34', '#ad2f43', '#cf4d58'],
    'rose_loam': ['#281311', '#3c1d19', '#522820', '#69352a', '#814536', '#9a5946'],
    'gravemoss_sod': ['#0d1511', '#152119', '#1f2f24', '#2a3f2f', '#38523b', '#4d684b'],
    'grave_loam': ['#0c0a0a', '#151111', '#1f1917', '#29221f', '#352c28', '#453a34'],
    'pale_sod': ['#6a6676', '#837f97', '#9e9ab0', '#b8b4c8', '#d0cddc', '#e9e7f1'],
    'pale_loam': ['#3c3834', '#504a44', '#645e56', '#787268', '#8c867a', '#a29c8e'],
    'glimmer_sod': ['#1c2842', '#2c3c5e', '#40547c', '#58709a', '#7892b8', '#a2badb'],
    'silver_loam': ['#282c38', '#363c4a', '#464d5c', '#586070', '#6c7484', '#848c9c'],
    'cinder_sod': ['#0f0b0b', '#1b1513', '#291f1b', '#372923', '#47352b', '#594335'],
    'char_loam': ['#0a0808', '#130f0f', '#1d1715', '#271f1b', '#332923', '#3f332b'],
    'gore_sod': ['#380a12', '#58121f', '#781b2b', '#982939', '#b63d4b', '#d26369'],
    'charnel_loam': ['#1d0b0b', '#2b1311', '#3b1b17', '#4b251f', '#5d3127', '#713d31'],
    # loose ground
    'blood_sand': ['#3a0a0e', '#510f14', '#68151a', '#7f1d21', '#972829', '#b13834'],
    'bone_sand': ['#8a806e', '#a29884', '#b6ad98', '#c8c0aa', '#d9d2bd', '#e8e2ce'],
    'ash_sand': ['#282626', '#363333', '#454040', '#544e4c', '#655e5b', '#7a726e'],
    'salt_sand': ['#9e9892', '#b4aea8', '#c6c1bb', '#d6d2cc', '#e5e2dd', '#f4f2ee'],
    'dune_sand': ['#8a5a22', '#a26c2b', '#b98136', '#cc9746', '#dcad5a', '#eac373'],
    'ember_gravel': ['#0e0b0b', '#1a1514', '#28201e', '#362c28', '#463a34', '#5a4c44'],
    # frost
    'rime_snow_block': ['#9ab2cb', '#b0c5da', '#c5d6e7', '#d8e5f1', '#e7f0f8', '#f6faff'],
    'sorrow_ice': ['#38386f', '#47498a', '#5860a3', '#6f7cbd', '#8b9bd5', '#b5c6ed'],
    'packed_sorrow_ice': ['#44468a', '#5359a1', '#646fb7', '#7a88cb', '#97a7de', '#c0cff2'],
    'wailing_ice': ['#140e34', '#211858', '#2f237b', '#40329e', '#5849c2', '#8781e8'],
    # rock
    'abyssal_slate': ['#0e0c12', '#16141c', '#1f1c27', '#292533', '#343040', '#433e52'],
    'gloomglass': ['#040204', '#0a0408', '#12060c', '#1c0a12', '#280e1a', '#3a1426'],
    'ashen_basalt': ['#1d1b1b', '#2b2927', '#393633', '#494541', '#5b5651', '#716b65'],
    'nightstone': ['#08080e', '#101018', '#181824', '#222232', '#2e2e42', '#3e3e56'],
    'ember_crust': ['#120403', '#200705', '#310b07', '#43100a', '#55170e', '#6a2014'],
    'blood_mud': ['#190608', '#290a0d', '#391013', '#491719', '#5b2021', '#6f2c2b'],
    'lumen_stem': ['#647472', '#80908a', '#9cada4', '#b6c5bb', '#cfdcd2', '#e8f4ec'],
    # crystal
    'vein_crystal_block': ['#3a0410', '#6a0a1c', '#a0142c', '#d42a40', '#ff6a6a', '#ffc8c0'],
    'pale_crystal_block': ['#3a4a7a', '#5a6ea8', '#7e96cc', '#a8bce8', '#d0dcff', '#ffffff'],
    'rime_crystal_block': ['#0e3a5a', '#1a5a80', '#2a80a8', '#4ab0d0', '#88dcf0', '#e0ffff'],
    'ember_crystal_block': ['#4a1004', '#8a2a06', '#c85a10', '#f08a20', '#ffc050', '#fff4b0'],
    'void_crystal_block': ['#12061e', '#260c40', '#3e1a66', '#5e2c94', '#8a4cc4', '#c89cff'],
    # flesh and bone
    'flesh': ['#380812', '#590e1c', '#7a1727', '#9c2535', '#bc3846', '#da666c'],
    'muscle': ['#36060f', '#560b17', '#771321', '#961e2c', '#b42f3c', '#cf4c55'],
    'marrow': ['#6a3a1e', '#8c5628', '#ae7434', '#c89448', '#dcb262', '#eed08a'],
    'bone': F.R['bone'],
    'pus': ['#6a3006', '#a85a0e', '#e09018', '#f8c040', '#ffe48a', '#fffbe0'],
    'ember': F.R['ember'],
}
DARK_GAP = '#241c14'  # the shadow between packed bones


def tex_rng(name, salt=0):
    return F.rng_for('ground:' + name, salt)


def grid(rows, legend):
    """A 16x16 hand-drawn sprite; rows are checked for size."""
    rows = [r for r in rows.strip('\n').split('\n')]
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), [len(r) for r in rows]
    return F.sprite('\n'.join(rows), legend), rows


def emit_of(rows, glow):
    return [(x, y, glow[k]) for y, row in enumerate(rows) for x, k in enumerate(row) if k in glow]


# ==================================================================== building blocks
def granular(rng, seeds=44, weights=(0, 2, 4, 4, 2, 0), sx=1.0, sy=1.0, drift=0.9, passes=1, bevel=False, gaps=None):
    """Vanilla dirt / gravel grain: small wrapped clumps with one tone each, a broad tone drift on
    top, optional bevel (gravel) and dark gaps, despeckled so single pixels never stand alone."""
    ids, dist, gap = F.voronoi(rng, seeds, sx, sy)
    w = np.array(weights, float)
    tones = rng.choice(len(w), size=seeds, p=w / w.sum())
    lv = tones[ids].astype(float)
    if drift:
        lv += np.round((F.fbm(rng, 2, 2) - .5) * 2 * drift)
    lv = np.clip(np.round(lv), 0, 5).astype(int)
    if bevel:
        lv = F.bevel(lv, ids)
    if gaps:
        lv = np.where(gap < gaps, 0, lv)
    lv = F.despeckle(np.clip(lv, 0, 5), passes)
    return np.clip(lv, 0, 5), ids, gap


def sandy(rng, quant=(.12, .4, .72, .93), base=4, mix=.45, passes=1):
    """Low-contrast grain: soft noise plus fine jitter, quantised into tones 1..5."""
    n = F.fbm(rng, base, 2) * (1 - mix) + rng.random((N, N)) * mix
    lv = np.digitize(n, np.quantile(n, list(quant))) + 1
    return F.despeckle(lv, passes)


def paint(lv, ramp):
    return F.paint_levels(np.clip(lv, 0, len(ramp) - 1), ramp)


def chip(im, x, y, light, dark, horizontal=True):
    """A 2px pebble or fragment: lit pixel, shaded pixel to its right (or below)."""
    put_px(im, x, y, light)
    put_px(im, x + 1, y, dark) if horizontal else put_px(im, x, y + 1, dark)


def spread_points(rng, n, gap=4):
    pts = []
    tries = 0
    while len(pts) < n and tries < 500:
        tries += 1
        p = (int(rng.integers(N)), int(rng.integers(N)))
        if all(min(abs(p[0] - q[0]), N - abs(p[0] - q[0])) + min(abs(p[1] - q[1]), N - abs(p[1] - q[1])) >= gap for q in pts):
            pts.append(p)
    return pts


# ==================================================================== soils
def loam_tex(name):
    rng = tex_rng(name)
    r = RAMP[name]
    lv, ids, gap = granular(rng, 110, (0, 3, 4, 4, 2, 0), drift=.25)
    im = paint(lv, r)
    emit = None
    pts = spread_points(rng, 7, 4)
    if name == 'rose_loam':  # dried rose-red clots and pale grit
        for i, (x, y) in enumerate(pts):
            chip(im, x, y, '#a8584a' if i % 2 else '#c49a86', r[1])
    elif name == 'grave_loam':  # peat with bone chips and root threads
        for i, (x, y) in enumerate(pts):
            if i % 3 == 0:
                chip(im, x, y, '#b0a888', '#5a5444')
            else:
                chip(im, x, y, r[4], r[0], i % 2 == 0)
    elif name == 'pale_loam':  # ash with bone grit
        for i, (x, y) in enumerate(pts):
            chip(im, x, y, '#d8d0bc' if i % 2 else '#b4ac98', r[1])
    elif name == 'silver_loam':  # blue clay with silver glints
        emit = []
        for i, (x, y) in enumerate(pts):
            if i % 2:
                chip(im, x, y, '#c8d4e8', r[1])
                emit.append((x, y, 90))
            else:
                chip(im, x, y, r[4], r[0], False)
    elif name == 'char_loam':  # charcoal soil, a few live embers
        e = ramp_rgb(RAMP['ember'])
        emit = []
        for i, (x, y) in enumerate(pts):
            if i % 3 == 0:
                put_px(im, x, y, e[3])
                put_px(im, x + 1, y, e[1])
                emit += [(x, y, 230), ((x + 1) % N, y, 120)]
            else:
                chip(im, x, y, r[5], r[0])
    elif name == 'charnel_loam':  # blood-dark soil, bone fragments, dried clots
        for i, (x, y) in enumerate(pts):
            if i % 2:
                chip(im, x, y, '#e2d6b8', '#7a6a52')
            else:
                chip(im, x, y, '#2a0608', r[2], False)
    return im, emit


def sod_top_tex(name):
    """Turf seen from above: a tight mat of short blades over a soft clumped base."""
    rng = tex_rng(name)
    r = RAMP[name]
    lv, ids, gap = granular(rng, 64, (0, 1, 3, 4, 2, 0), drift=.6)
    for _ in range(24):  # blades: lit tip with a shaded root under it
        x, y = int(rng.integers(N)), int(rng.integers(N))
        lv[y, x] = 5 if rng.random() < .35 else 4
        lv[(y + 1) % N, x] = max(1, lv[(y + 1) % N, x] - 1)
    im = paint(lv, r)
    emit = None
    pts = spread_points(rng, 6, 5)
    if name == 'thorn_sod':  # pale thorns and rose buds in the crimson moss
        for i, (x, y) in enumerate(pts):
            if i % 2:
                put_px(im, x, y, '#ead6bc')
                put_px(im, x + 1, y + 1, '#2a0a10')
            else:
                put_px(im, x, y, '#ff5a72')
                put_px(im, x + 1, y, '#a01830')
    elif name == 'gravemoss_sod':  # grey-green moss with tiny pale caps
        for i, (x, y) in enumerate(pts):
            if i % 3 == 0:
                put_px(im, x, y, '#c8c0a0')
                put_px(im, x, y + 1, '#5a5a44')
            else:
                put_px(im, x, y, '#6c8a68')
    elif name == 'pale_sod':  # ashen white grass with bone flecks
        for i, (x, y) in enumerate(pts):
            for k in range(2 + i % 2):
                put_px(im, x + k, y, '#f6f2e2')
            put_px(im, x, y + 1, '#8a8698')
    elif name == 'glimmer_sod':  # silver-blue moss with star glints
        emit = []
        for i, (x, y) in enumerate(pts):
            put_px(im, x, y, '#ffffff')
            emit.append((x, y, 254))
            if i % 2 == 0:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    put_px(im, x + dx, y + dy, '#b8d4ff')
                    emit.append(((x + dx) % N, (y + dy) % N, 110))
    elif name == 'cinder_sod':  # ash crust with ember cracks
        e = ramp_rgb(RAMP['ember'])
        emit = []
        for k in range(2):
            path = F.worm(rng, 7, dirs=((1, 0), (1, 1), (0, 1), (1, -1)), turn=.4)
            for i, (x, y) in enumerate(path):
                hot = i in (2, 3, 4)
                put_px(im, x, y, e[4] if hot else e[2])
                emit.append((x, y, 254 if hot else 170))
        for (x, y) in pts[:4]:
            put_px(im, x, y, '#7a706a')
    elif name == 'gore_sod':  # matted flesh: wet glints, clots, bone chips
        for i, (x, y) in enumerate(pts):
            if i % 3 == 0:
                put_px(im, x, y, '#ffc0c0')
                put_px(im, x + 1, y, r[5])
            elif i % 3 == 1:
                put_px(im, x, y, '#20040a')
                put_px(im, x, y + 1, '#3a0810')
            else:
                chip(im, x, y, '#ecdfc4', '#8a7a62')
    return im, emit


def sod_side_tex(name, top_im, loam_im, top_emit):
    """Grass-block side: loam with the turf hanging over the top edge in a ragged fringe."""
    rng = tex_rng(name, 5)
    r = ramp_rgb(RAMP[name])
    im = loam_im.copy()
    depth, d = [], 3
    for x in range(N):
        d = int(np.clip(d + rng.choice([-1, 0, 0, 1]), 2, 4))
        depth.append(d)
    for x in rng.choice(N, 4, replace=False):  # a few long drips
        depth[x] = min(7, depth[x] + 2 + int(rng.integers(2)))
    emit = []
    gore = name == 'gore_sod'
    for x in range(N):
        for y in range(depth[x]):
            if y == 0 and x % 4 == 1:
                c = r[4]
            elif y == depth[x] - 1:
                c = r[1] if not gore or depth[x] < 5 else '#4a0610'
            else:
                c = top_im.getpixel((x, (y * 5 + x) % N))[:3]
            put_px(im, x, y, c)
            if top_emit and y > 0 and y < depth[x] - 1 and ((x, (y * 5 + x) % N) in {(a, b) for a, b, _ in top_emit}):
                emit.append((x, y, 200))
        under = im.getpixel((x, depth[x] % N))
        put_px(im, x, depth[x], tuple(int(v * .72) for v in under[:3]))
    return im, emit or None


# ==================================================================== sands and gravel
def sand_tex(name):
    rng = tex_rng(name)
    r = RAMP[name]
    emit = None
    if name == 'ember_gravel':  # vanilla gravel layout: rounded pebbles, bevelled, some still burning
        ids, dist, gap = F.voronoi(rng, 18, 1.0, 1.1)
        tones = rng.choice([1, 2, 3, 4], size=18, p=[.2, .35, .3, .15])
        lv = F.bevel(tones[ids].astype(int), ids)
        lv = np.where(gap < .5, 0, lv)
        lv = F.despeckle(np.clip(lv, 0, 5), 1)
        im = paint(lv, r)
        e = ramp_rgb(RAMP['ember'])
        emit = []
        hot = set(int(i) for i in rng.choice(18, 3, replace=False))
        for y in range(N):
            for x in range(N):
                if ids[y, x] in hot and gap[y, x] >= .5:
                    k = int(np.clip(lv[y, x] - 1, 1, 4))
                    put_px(im, x, y, e[k])
                    emit.append((x, y, 120 + 30 * k))
        return im, emit
    if name == 'dune_sand':  # wind ripples across golden-ochre grain
        lv = sandy(rng, (.1, .35, .7, .95), mix=.35)
        ys, xs = np.mgrid[0:N, 0:N]
        ph = 2 * np.pi * xs / N
        wave = (ys + 1.4 * np.sin(ph) + .6 * np.sin(2 * ph + 1.3)) % 5
        lv = lv + (wave < 1) - ((wave >= 1) & (wave < 2))
        im = paint(np.clip(lv, 1, 5), r)
        return im, None
    lv = sandy(rng, (.12, .4, .72, .93), mix=.45)
    im = paint(lv, r)
    pts = spread_points(rng, 8, 4)
    if name == 'blood_sand':  # clotted grains and a few bright glints
        for i, (x, y) in enumerate(pts):
            if i % 3 == 0:
                put_px(im, x, y, '#d8504a')
            else:
                chip(im, x, y, '#2a0608', r[1], i % 2 == 0)
    elif name == 'bone_sand':  # ground bone: splinters with shadow, dark pores
        for i, (x, y) in enumerate(pts):
            if i % 2:
                put_px(im, x, y, '#fbf6e6')
                put_px(im, x + 1, y, '#fbf6e6')
                put_px(im, x + 1, y + 1, '#8a7e66')
            else:
                put_px(im, x, y, '#6e6452')
    elif name == 'ash_sand':  # grey ash with faint wailing faces, like soul sand
        for (x, y) in pts[:2]:
            for dx, dy in ((0, 0), (2, 0), (1, 2)):
                put_px(im, x + dx, y + dy, r[0])
            put_px(im, x + 1, y + 3, r[1])
        for (x, y) in pts[2:]:
            put_px(im, x, y, r[5])
    elif name == 'salt_sand':  # crystalline sparkle
        for i, (x, y) in enumerate(pts):
            put_px(im, x, y, '#ffffff')
            put_px(im, x + 1, y + 1, r[1])
    return im, emit


# ==================================================================== frost
def snow_tex(name):
    rng = tex_rng(name)
    r = RAMP['rime_snow_block']
    n = F.fbm(rng, 2, 2)
    lv = np.full((N, N), 4) - (n < .3) + (n > .78)
    for k in range(3):  # soft diagonal drifts, like vanilla snow
        x0, y0 = int(rng.integers(N)), int(rng.integers(N))
        for i in range(int(rng.integers(6, 10))):
            lv[(y0 + i) % N, (x0 + i) % N] = 5
            if i % 3 == 1:
                lv[(y0 + i + 1) % N, (x0 + i) % N] = 3
    im = paint(F.despeckle(lv, 1), r)
    for (x, y) in spread_points(rng, 3, 6):  # frost glints, faintly cyan
        put_px(im, x, y, '#e6fbff')
    return im, None


def ice_tex(name, frame=0):
    rng = tex_rng(name)
    r = RAMP[name]
    emit = None
    n = F.fbm(rng, 2, 3)
    if name == 'packed_sorrow_ice':
        ids, dist, gap = F.voronoi(rng, 6, 1.0, 1.0)
        lv = np.digitize(n, [.25, .5, .78]) + 1
        lv = np.where(gap < .6, 5, lv)  # whitish cracks between the packed plates
    else:
        lv = np.digitize(n, [.3, .55, .8]) + 1
    lv = F.despeckle(lv, 1)
    streaks = []
    for k in range(4 if name != 'wailing_ice' else 3):  # "/" streaks, like vanilla ice
        x0, y0 = int(rng.integers(N)), int(rng.integers(N))
        ln = int(rng.integers(4, 8))
        for i in range(ln):
            lv[(y0 - i) % N, (x0 + i) % N] = 5
            lv[(y0 - i) % N, (x0 + i + 1) % N] = max(lv[(y0 - i) % N, (x0 + i + 1) % N], 4)
            streaks.append(((x0 + i) % N, (y0 - i) % N))
    im = paint(lv, r)
    if name == 'wailing_ice':  # streaks glow; two ghostly wisps curl in the depth
        emit = []
        for x, y in streaks:
            put_px(im, x, y, '#b8f4ff')
            emit.append((x, y, 220))
        for k, (cx, cy) in enumerate([(4, 10), (11, 4)]):
            for i in range(6):
                a = i * .7 + k
                x, y = int(round(cx + 2.2 * math.cos(a))), int(round(cy + 1.6 * math.sin(a) - i * .3))
                put_px(im, x, y, '#7a9cf0' if i < 4 else '#5a6ad0')
                emit.append((x % N, y % N, 150 - i * 15))
    if name == 'sorrow_ice':
        px = im.load()
        for y in range(N):
            for x in range(N):
                c = px[x, y]
                px[x, y] = c[:3] + (176 + 12 * int(lv[y, x] >= 4),)
    return im, emit


# ==================================================================== rock
def abyssal_tex(face):
    rng = tex_rng('abyssal_slate_' + face)
    r = RAMP['abyssal_slate']
    if face == 'side':  # deepslate-like: horizontally drawn clumps, cleavage gaps
        ids, dist, gap = F.voronoi(rng, 14, 1.0, 2.4)
        tones = rng.choice([1, 2, 2, 3, 3, 4], size=14)
        lv = tones[ids].astype(int) + np.round((F.fbm(rng, 2, 2, aniso=2) - .5) * 1.6).astype(int)
        lv = F.bevel(lv, ids)
        lv = np.where(gap < .45, 0, lv)
    elif face == 'top':
        ids, dist, gap = F.voronoi(rng, 10, 1.0, 1.0)
        tones = rng.choice([1, 2, 3, 3, 4], size=10)
        lv = F.bevel(tones[ids].astype(int), ids)
        lv = np.where(gap < .55, 0, lv)
    else:  # cobbled
        ids, dist, gap = F.voronoi(rng, 8, 1.0, 1.25)
        tones = rng.choice([2, 3, 3, 4], size=8)
        lv = F.bevel(tones[ids].astype(int), ids, up=1, down=1)
        lv = np.where(gap < .85, 0, lv)
        lv = np.where((gap >= .85) & (gap < 1.3) & (F.nb(ids, 0, 1) == ids), np.minimum(lv, 2), lv)
    lv = F.despeckle(np.clip(lv, 0, 5), 1)
    im = paint(lv, r)
    for (x, y) in spread_points(rng, 3, 6):  # faint violet glint: abyssal, not deepslate
        if lv[y, x] >= 2:
            put_px(im, x, y, '#5a4a80')
    return im


def ore_tex(name):
    """Abyssal ores: the slate side with nodes drawn like their vanilla counterparts."""
    rng = tex_rng(name)
    im = abyssal_tex('side')
    kind = name.split('_')[1]
    ramp = {'coal': ['#060608', '#141418', '#26262c', '#3c3c46'], 'iron': ['#5a3a2c', '#9a6a50', '#d0a084', '#f0cdb0'],
            'gold': ['#6e4806', '#c08a14', '#f4cc34', '#fff08a'], 'diamond': ['#0a4e52', '#16a4a8', '#54e4dc', '#d0fff8']}[kind]
    node = {'coal': ["0110", "1221", "1231", "0110"], 'iron': [".12.", "1232", "2321", ".11."],
            'gold': [".1.", "123", ".2."], 'diamond': ["..3.", ".23.", "121.", ".1.."]}[kind]
    spots = {'coal': 5, 'iron': 5, 'gold': 6, 'diamond': 5}[kind]
    for x0, y0 in spread_points(rng, spots, 6):
        for dy, row in enumerate(node):
            for dx, k in enumerate(row):
                if k not in '.0':
                    put_px(im, x0 + dx, y0 + dy, ramp[int(k)])
                elif k == '0':
                    put_px(im, x0 + dx, y0 + dy, ramp[0])
    return im


def gloomglass_tex(weeping):
    rng = tex_rng('gloomglass')
    r = RAMP['gloomglass']
    n1, n2 = F.fbm(rng, 3, 2), F.fbm(rng, 2, 2)
    lv = np.digitize(n1, [.35, .6, .82]) + (n2 > .8)
    lv = F.despeckle(lv, 1)
    im = paint(lv, r)
    for k, (x, y) in enumerate(spread_points(rng, 5, 5)):  # crimson-violet sheen, the gloom in the glass
        for i in range(2 + k % 2):
            put_px(im, x + i, y - i, '#7a2a50' if i else '#b04a78')
    if not weeping:
        return im, None
    emit = []
    rng2 = tex_rng('weeping_gloomglass')
    for x, y0 in spread_points(rng2, 6, 4):  # crimson tears creeping down the face
        ln = int(rng2.integers(3, 7))
        for i in range(ln):
            c = '#ff9ab8' if i == ln - 1 else '#ff3a6a' if i >= ln - 3 else '#a8143e'
            put_px(im, x, y0 + i, c)
            emit.append((x, (y0 + i) % N, 254 if i >= ln - 3 else 160))
    return im, emit


def basalt_tex(kind, face):
    rng = tex_rng('ashen_basalt_' + kind + face)
    r = RAMP['ashen_basalt']
    ys, xs = np.mgrid[0:N, 0:N]
    if face == 'top':
        cx = cy = 7.5
        d = np.sqrt((xs - cx) ** 2 + (ys - cy) ** 2)
        if kind == 'polished':
            d = np.maximum(abs(xs - cx), abs(ys - cy))
        lv = 3 - (np.floor(d) % 3 == 0) + (d < 1.6)
        lv = np.where((xs == 0) | (ys == 0), 4, lv)
        lv = np.where((xs == 15) | (ys == 15), 1, lv)
        lv = lv + np.round((F.fbm(rng, 2, 2) - .5) * 1.2).astype(int)
        return paint(F.despeckle(np.clip(lv, 0, 5), 1), r)
    if kind == 'smooth':
        n = F.fbm(rng, 2, 3)
        lv = np.digitize(n, [.25, .7, .92]) + 1
        return paint(F.despeckle(lv, 1), r)
    col = F.fbm(rng, 4, 2, aniso=1)[0]
    base = np.digitize(col, [.3, .55, .8]) + 1
    lv = np.tile(base, (N, 1)) + np.round((F.fbm(rng, 2, 2) - .5) * 1.4).astype(int)
    if kind == 'polished':
        lv = np.tile(np.where(xs[0] % 4 == 1, 3, 2), (N, 1))
        lv = np.where((xs == 0), 4, np.where(xs == 15, 1, lv))
    else:
        for x in rng.choice(np.arange(1, N - 1), 3, replace=False):  # vertical cleavage
            for y in range(N):
                if (y + x) % 7 != 0:
                    lv[y, x] = 0
                    lv[y, (x + 1) % N] = max(lv[y, (x + 1) % N], 4)
    return paint(F.despeckle(np.clip(lv, 0, 5), 1), r)


def nightstone_tex(kind):
    rng = tex_rng('nightstone_' + kind)
    r = RAMP['nightstone']
    if kind == 'polished':
        ys, xs = np.mgrid[0:N, 0:N]
        lv = np.full((N, N), 2) + (F.fbm(rng, 2, 2) > .75)
        lv = np.where((xs == 0) | (ys == 0), 4, lv)
        lv = np.where((xs == 15) | (ys == 15), 0, lv)
        lv = np.where(((xs == 1) | (ys == 1)) & (xs < 15) & (ys < 15), 3, lv)
        lv = np.where(((xs == 14) | (ys == 14)) & (xs > 0) & (ys > 0), 1, lv)
        im = paint(lv, r)
        for t in range(5):  # one soft sheen
            put_px(im, 4 + t, 3 + t, r[4])
        return im, None
    ids, dist, gap = F.voronoi(rng, 11, 1.0, 1.0)
    tones = rng.choice([1, 2, 2, 3, 3, 4], size=11)
    lv = F.bevel(tones[ids].astype(int), ids)
    lv = np.where(gap < .4, 0, lv)
    im = paint(F.despeckle(np.clip(lv, 0, 5), 1), r)
    emit = None
    if kind == 'gilded':  # gold nuggets set in the stone, like gilded blackstone
        g = ['#6e4806', '#b07c10', '#e8b828', '#fff08a']
        for x, y in spread_points(rng, 6, 5):
            for dx, dy, k in [(0, 0, 2), (1, 0, 3), (0, 1, 1), (1, 1, 2), (-1, 1, 0)]:
                put_px(im, x + dx, y + dy, g[k])
    return im, emit


def magma_frames(frames=6):
    rng = tex_rng('ember_magma')
    ids, dist, gap = F.voronoi(rng, 9, 1.0, 1.0)
    tones = rng.choice([1, 2, 2, 3], size=9)
    crust = F.bevel(tones[ids].astype(int), ids)
    out = []
    for f in range(frames):
        t = .5 + .5 * math.cos(2 * math.pi * f / frames)
        im = paint(F.despeckle(np.clip(crust, 0, 5), 1), RAMP['ember_crust'])
        e = ramp_rgb(RAMP['ember'])
        emit = []
        for y in range(N):
            for x in range(N):
                g = gap[y, x]
                if g < .45:
                    k = 4 if t > .4 or (x + y) % 3 else 3
                    put_px(im, x, y, e[k])
                    emit.append((x, y, 254))
                elif g < .95:
                    put_px(im, x, y, lerp_hex(RAMP['ember'][1], RAMP['ember'][2], t))
                    emit.append((x, y, int(120 + 80 * t)))
                elif dist[y, x] < .9 and tones[ids[y, x]] == 1:  # a cooling heart in the darkest cells
                    put_px(im, x, y, RAMP['ember'][1])
                    emit.append((x, y, 90))
        out.append((im, emit))
    return out


def mud_tex():
    rng = tex_rng('blood_mud')
    r = RAMP['blood_mud']
    ys, xs = np.mgrid[0:N, 0:N]
    ph = 2 * np.pi * xs / N
    wave = ys + 1.3 * np.sin(ph + .4) + .6 * np.sin(2 * ph + 1.9)
    lv = 2 + np.round(1.1 * np.sin(wave * 2 * np.pi / 5.3)).astype(int) + np.round((F.fbm(rng, 2, 2) - .5) * 1.2).astype(int)
    im = paint(F.despeckle(np.clip(lv, 0, 4), 1), r)
    for i, (x, y) in enumerate(spread_points(rng, 6, 5)):
        if i % 2:  # wet gleam
            put_px(im, x, y, '#9a4444')
            put_px(im, x + 1, y, r[5])
        else:  # clot
            put_px(im, x, y, '#120204')
    return im


def stem_tex(face):
    rng = tex_rng('lumen_stem_' + face)
    r = RAMP['lumen_stem']
    emit = []
    ys, xs = np.mgrid[0:N, 0:N]
    if face == 'side':
        col = np.array([3, 4, 3, 3, 2, 3, 4, 4, 3, 2, 3, 3, 4, 3, 2, 3])
        lv = np.tile(col, (N, 1)) + np.round((F.fbm(rng, 2, 2, aniso=1) - .5) * 1.4).astype(int)
        im = paint(F.despeckle(np.clip(lv, 1, 5), 1), r)
        for k, x0 in enumerate((2, 8, 13)):  # luminous fibres in the stalk
            for y in range(N):
                x = int(round(x0 + .8 * math.sin(2 * math.pi * y / N + k * 2)))
                put_px(im, x, y, '#8af6dc' if (y + k) % 5 else '#e0fff4')
                emit.append((x % N, y, 200 if (y + k) % 5 else 254))
    else:
        d = np.sqrt((xs - 7.5) ** 2 + (ys - 7.5) ** 2)
        lv = 4 - (np.floor(d * 1.1) % 3 == 0) + np.round((F.fbm(rng, 2, 2) - .5)).astype(int)
        im = paint(np.clip(lv, 1, 5), r)
        for y in range(N):
            for x in range(N):
                if d[y, x] < 2.6:
                    put_px(im, x, y, '#bafff0' if d[y, x] < 1.4 else '#6ae0c4')
                    emit.append((x, y, 254 if d[y, x] < 1.4 else 180))
    return im, emit


# ==================================================================== crystal blocks
def crystal_block_tex(name):
    rng = tex_rng(name)
    r = RAMP[name]
    pts = rng.random((7, 2)) * N
    ids, dist, gap = F.voronoi(rng, 7, 1.0, 1.0, pts=pts)
    tone = rng.choice([2, 3, 3, 4], size=7)
    ys, xs = np.mgrid[0:N, 0:N]
    dx = (xs + .5 - pts[ids, 0] + N / 2) % N - N / 2
    dy = (ys + .5 - pts[ids, 1] + N / 2) % N - N / 2
    lv = tone[ids] + (dx + dy < -2.2) - (dx + dy > 2.6)  # each facet lit from the top left
    top = (F.nb(ids, 0, -1) != ids) | (F.nb(ids, -1, 0) != ids)
    bot = (F.nb(ids, 0, 1) != ids) | (F.nb(ids, 1, 0) != ids)
    lv = np.where(top & ~bot, 5, np.where(bot, 1, lv))
    lv = F.despeckle(np.clip(lv, 0, 5), 1)
    im = paint(lv, r)
    emit = [(x, y, 254 if lv[y, x] >= 4 else 190 if lv[y, x] >= 2 else 110) for y in range(N) for x in range(N)]
    return im, emit


# ==================================================================== flesh and bone
def flesh_base(name, shift=0):
    rng = tex_rng(name)
    pts = rng.random((8, 2)) * N
    ids, dist, gap = F.voronoi(rng, 8, 1.0, 1.15, pts=pts)
    ys, xs = np.mgrid[0:N, 0:N]
    dx = (xs + .5 - pts[ids, 0] + N / 2) % N - N / 2
    dy = (ys + .5 - pts[ids, 1] + N / 2) % N - N / 2
    bulge = np.clip(gap / 3.2, 0, 1)
    lv = 1.2 + bulge * 3.0 - .14 * (dx + dy) + shift
    lv = np.where(gap < .55, 0, np.where(gap < 1.0, np.minimum(lv, 1.6), lv))
    lv = F.despeckle(np.clip(np.round(lv), 0, 5).astype(int), 1)
    im = paint(lv, RAMP['flesh'])
    for k, (px_, py_) in enumerate(pts):  # wet speculars on the upper left of every bulge
        x, y = int(px_) - 1, int(py_) - 1
        if gap[y % N, x % N] > 1.2:
            put_px(im, x, y, '#ffd8d8')
            put_px(im, x + 1, y, RAMP['flesh'][5])
            if k % 2:
                put_px(im, x, y + 1, RAMP['flesh'][5])
    return im, ids, gap, rng


def flesh_tex(name, frame=0, frames=1):
    if name == 'flesh_block':
        im, ids, gap, rng = flesh_base(name)
        for k in range(2):  # dark vessels under the skin
            for (x, y) in F.worm(rng, 6, dirs=((1, 0), (1, 1), (0, 1), (1, -1)), turn=.5):
                put_px(im, x, y, '#4a0a2e')
        return im, None
    if name == 'veined_flesh':
        im, ids, gap, rng = flesh_base(name, -.4)
        emit = []
        for k, path in enumerate([F.vein(-2, 10, 4, 1.6, 1.2, .3, .4), F.vein(6, 18, 11, 1.2, 1.4, 1.8, -.3), F.vein(3, 9, 13, .8, 1.6, 0, -.8)]):
            for i, (x, y) in enumerate(path):
                put_px(im, x, y, '#ff3a4a' if k < 2 else '#d01e34')
                emit.append((x, y, 240 if k < 2 else 180))
                if k == 0 and i % 2 == 0:
                    put_px(im, x, y + 1, '#8a0a1e')
                    emit.append((x, (y + 1) % N, 80))
        for (x, y) in F.worm(rng, 6, dirs=((1, 0), (1, 1), (0, 1)), turn=.5):
            put_px(im, x, y, '#4a1a5e')  # a blue-violet vein for contrast
        return im, emit
    if name == 'pustule_block':
        im, ids, gap, rng = flesh_base(name, -.8)
        t = .5 + .5 * math.cos(2 * math.pi * frame / max(frames, 1))
        p = ramp_rgb(RAMP['pus'])
        emit = []
        for k, (cx, cy) in enumerate([(4, 4), (12, 6), (6, 12), (13, 13)]):
            rad = 2.3 + (.35 * math.sin(2 * math.pi * frame / max(frames, 1) + k * 1.7) if frames > 1 else 0)
            for y in range(cy - 4, cy + 5):
                for x in range(cx - 4, cx + 5):
                    d = math.hypot(x - cx + .3, y - cy + .3)
                    if d < rad * .45:
                        c, e = p[5] if t > .5 else p[4], 254
                    elif d < rad * .8:
                        c, e = p[4] if t > .5 else p[3], 240
                    elif d < rad:
                        c, e = p[2], 200
                    elif d < rad + .9:
                        c, e = '#d0303e', 70  # inflamed rim
                    else:
                        continue
                    put_px(im, x, y, c)
                    emit.append((x % N, y % N, e))
            put_px(im, cx - 1, cy - 1, '#ffffff')
        return im, emit
    if name == 'marrow_block':  # spongy bone: struts, marrow, dark pores
        rng = tex_rng(name)
        ids, dist, gap = F.voronoi(rng, 14, 1.0, 1.0)
        lv = np.where(gap < .55, 5, np.where(gap < 1.0, 4, np.where(dist < 1.1, 0, np.where(dist < 1.8, 1, 2))))
        lv = F.despeckle(lv, 1)
        im = paint(lv, RAMP['marrow'])
        px = im.load()
        for y in range(N):
            for x in range(N):
                if lv[y, x] == 0:
                    px[x, y] = F.rgb('#4a140e')[:3] + (255,)
                elif lv[y, x] == 1:
                    px[x, y] = F.rgb('#8a2a1a')[:3] + (255,)
        return im, None
    if name == 'skull_pile':
        b = ramp_rgb(RAMP['bone'])
        skull = ["..hhhh..",
                 ".hBBBBh.",
                 "hBBBBBBd",
                 "BeeBBeed",
                 "BeeBBeed",
                 "dBBnnBBd",
                 ".dtTtTd.",
                 "..dddd.."]
        legend = {'h': b[5], 'B': b[4], 'd': b[2], 'e': '#1c120c', 'n': '#3a2a1c', 't': b[3], 'T': '#4a3a2a'}
        im = Image.new('RGBA', (N, N), F.rgb(DARK_GAP)[:3] + (255,))
        rng = tex_rng(name)
        for (ox, oy) in [(0, 0), (8, 0), (4, 8), (12, 8)]:
            for dy, row in enumerate(skull):
                for dx, k in enumerate(row):
                    if k != '.':
                        put_px(im, ox + dx, oy + dy, legend[k])
        for (x, y) in [(7, 6), (3, 15), (11, 15), (15, 6)]:  # bone ends wedged in the gaps
            put_px(im, x, y, b[3])
        return im, None
    raise KeyError(name)


def sinew_tex(face):
    rng = tex_rng('sinew_' + face)
    m = ramp_rgb(RAMP['muscle'])
    if face == 'side':
        base = np.array([3, 4, 3, 2, 1, 2, 3, 4, 4, 3, 2, 2, 3, 4, 3, 2])
        ys, xs = np.mgrid[0:N, 0:N]
        lv = base[xs] + np.round(.6 * np.sin(2 * np.pi * ys / N * 2 + xs * .7)).astype(int)
        lv = np.where(base[xs] == 1, 0, lv)
        im = paint(F.despeckle(np.clip(lv, 0, 5), 1), RAMP['muscle'])
        for x0, ph in ((5, 0), (12, 2.2)):  # white tendon bands
            for y in range(N):
                x = int(round(x0 + .9 * math.sin(2 * math.pi * y / N + ph)))
                put_px(im, x, y, '#ece0d0')
                put_px(im, x + 1, y, '#a8988a')
        for x, y in spread_points(rng, 4, 6):
            put_px(im, x, y, '#f4a0a0')  # wet glint
        return im
    ids, dist, gap = F.voronoi(rng, 6, 1.0, 1.0)
    lv = np.where(dist < 1.2, 4, np.where(dist < 2.4, 3, 2))
    lv = np.where(gap < .7, 5, lv)
    im = paint(F.despeckle(lv, 1), RAMP['muscle'])
    px = im.load()
    for y in range(N):
        for x in range(N):
            if gap[y, x] < .7:
                px[x, y] = F.rgb('#d8c8b8' if (x + y) % 3 else '#b0a090')[:3] + (255,)
    return im


def bone_mass_tex(face):
    b = ramp_rgb(RAMP['bone'])
    im = Image.new('RGBA', (N, N), F.rgb(DARK_GAP)[:3] + (255,))
    if face == 'side':  # three bones standing side by side, knuckled at the joints
        for (x0, w, knob) in [(0, 4, 3), (5, 5, 10), (11, 4, 6)]:
            for y in range(N):
                wide = abs(((y - knob) % N + N // 2) % N - N // 2) <= 1
                lo, hi = x0 - (1 if wide else 0), x0 + w - 1 + (1 if wide else 0)
                for x in range(lo, hi + 1):
                    t = (x - lo) / max(1, hi - lo)
                    k = 5 if t < .2 else 4 if t < .5 else 3 if t < .8 else 2
                    if (y - knob) % N == 2:
                        k = max(1, k - 2)  # the joint line
                    put_px(im, x, y, b[k])
        put_px(im, 7, 5, b[1])
        put_px(im, 7, 6, b[1])
        put_px(im, 2, 12, b[2])
        return im
    for (cx, cy) in [(4, 4), (12, 4), (8, 11), (0, 11)]:  # cut ends with marrow cores
        for y in range(cy - 4, cy + 5):
            for x in range(cx - 4, cx + 5):
                d = math.hypot(x - cx, y - cy)
                if d < 1.2:
                    c = '#8a3a22'
                elif d < 1.9:
                    c = '#b8683a'
                elif d < 3.3:
                    c = b[5] if (x - cx) + (y - cy) < -1 else b[4] if (x - cx) + (y - cy) < 2 else b[3]
                elif d < 3.9:
                    c = b[2]
                else:
                    continue
                put_px(im, x, y, c)
    return im


def vertebra_tex(face):
    b = ramp_rgb(RAMP['bone'])
    im = Image.new('RGBA', (N, N), F.rgb(DARK_GAP)[:3] + (255,))
    if face == 'side':  # stacked vertebral bodies with cartilage discs between
        for y0 in (0, 8):
            for y in range(6):
                for x in range(N):
                    k = [5, 4, 4, 3, 2, 1][y]
                    if x in (0, 15) and y in (1, 2, 3):
                        k = 3
                    if 6 <= x <= 9 and y in (2, 3):
                        k = min(k, 2)
                    put_px(im, x, y0 + y, b[k])
            for x in range(N):
                put_px(im, x, y0 + 6, '#9a3a3c' if x % 4 else '#c8605a')
                put_px(im, x, y0 + 7, '#5a1a20')
        for x, y in [(7, 2), (8, 2), (7, 10), (8, 10)]:
            put_px(im, x, y, '#3a2a1e')  # nutrient foramen
        return im
    for y in range(N):  # one vertebra seen end-on: body, arch, canal, processes
        for x in range(N):
            dbody = math.hypot(x - 7.5, y - 5.5)
            dcanal = math.hypot(x - 7.5, y - 11.2)
            c = None
            if dbody < 4.4:
                c = b[5] if (x - 7.5) + (y - 5.5) < -2.5 else b[4] if dbody < 3.6 else b[3]
                if dbody < 1.6:
                    c = '#c8a878'
            elif dcanal < 1.6:
                c = '#120a06'
            elif dcanal < 3.2:
                c = b[4] if y < 11 else b[3]
            elif 9.5 <= y <= 10.5 and 1 <= x <= 14:
                c = b[4] if y < 10 else b[2]
            elif 6.5 <= x <= 8.5 and y >= 13:
                c = b[3]
            if c:
                put_px(im, x, y, c)
    return im


# ==================================================================== sprites: gore, glow plants, fangs
SPRITES = {
    'bloodbell': ("""
................
......ssss......
.....s.SS.s.....
....s..S...s....
...s...S....s...
..hRr..S...hRr..
.hRRRr.S..hRRRr.
.RRoRr.S..RRoRr.
.rRooR.S..rRooR.
..rOOr.S...rOOr.
...oO..S....oO..
....o..S.....o..
.......S........
...gG..S..Gg....
....gGGSGGg.....
.....ggSgg......
""", dict(s='#2e0c14', S='#4a1620', R='#c0182e', r='#6e0a1c', h='#ff6a78', o='#ffe0b0', O='#ff7050', g='#3a0e18', G='#5e1a26'),
        {'o': 254, 'O': 220, 'R': 110, 'h': 180}),
    'wisp_lily': ("""
.......w........
......wWw.......
.......w........
................
.....p...p......
....pPp.pPp.....
.....pPYPp......
...pPPYYYPPp....
....pPPYPPp.....
......pPp.......
.......s........
......ss...l....
..l...s...lL....
..Ll..s..lL.....
...lL.s.lL......
....lLsLl.......
""", dict(w='#bfffe0', W='#ffffff', p='#a8c8b0', P='#e8f8ec', Y='#d0ff9a', s='#3a4a3a', l='#2a3a2e', L='#4e6a50'),
        {'W': 254, 'w': 180, 'Y': 254, 'P': 120}),
    'marrowlight': ("""
................
...oO...........
..oOOo......oO..
..OooO.....oOOo.
...BB......OooO.
...Bb.......BB..
....Bb......Bb..
....Bb..oO..Bb..
.....Bb.OO.Bb...
.....Bb..B.Bb...
......BbBbBb....
......BBbBb.....
.......BBb......
......dBBbd.....
.....dddBddd....
................
""", dict(B='#e8dcc0', b='#a8987a', o='#ffd070', O='#ff9a30', d='#4a3c2c'), {'o': 254, 'O': 230}),
    'rime_bloom': ("""
................
.......c........
.......C........
...c...C...c....
....C..C..C.....
.....CcWcC......
..cCCcWYWcCCc...
.....CcWcC......
....C..C..C.....
...c...C...c....
.......s........
.......s........
....fF.s.Ff.....
.....fFsFf......
......fsf.......
.......s........
""", dict(c='#7ad0f0', C='#c8f4ff', W='#ffffff', Y='#a0fff0', s='#3a5a78', f='#4a7898', F='#9cc8e0'),
        {'c': 150, 'C': 200, 'W': 254, 'Y': 254}),
    'void_orchid': ("""
................
................
....vV....Vv....
...vVVv..vVVv...
...vVVVvvVVVv...
....vVVMMVVv....
......vMmMv.....
.....vVmMmVv....
....vVv.m.vVv...
....vv..k..vv...
........k.......
........k.......
.....dD.k.......
......dDk..Dd...
.......dkDDd....
........k.......
""", dict(v='#3a1a66', V='#7a3ac0', M='#ff4ad8', m='#c020a0', k='#1a0e24', d='#1e1030', D='#3a2456'),
        {'V': 120, 'M': 254, 'm': 200}),
    'salt_lantern': ("""
................
.......k........
......hWh.......
.....hWWWl......
.....WWLWl......
.....hWWWl......
.....hWLWl......
......lWl.......
.......k........
.......k........
....xX.k........
.....xXk...Xx...
.......k..Xx....
......xkXXx.....
...xXX.k........
.......k........
""", dict(k='#5a5650', W='#ffffff', L='#e4f2ff', h='#d0dcea', l='#8e98a4', x='#8a8680', X='#d4d0c8'),
        {'W': 254, 'L': 230, 'h': 180, 'l': 90}),
    'clotbloom': ("""
................
................
................
.....pP..Pp.....
....pPPp.PPp....
...pPPrOOrPPp...
...pPrOooOrPp...
..pPPrOooOrPPp..
...pPPrOOrPPp...
....pPPrrPPp....
......pTTp......
.......TT.......
.....fFTT.......
....fF.TT.Ff....
.......TTFf.....
.......TT.......
""", dict(p='#4a0814', P='#8a1424', r='#c02030', O='#ff6a30', o='#ffd0a0', T='#5a1018', f='#3a0a12', F='#6a1a24'),
        {'O': 230, 'o': 254, 'r': 120}),
    'flesh_growth': ("""
................
................
..h.......h.....
.hFf.....hFf....
.FFf..h..FFf....
.fFf.hFf.fFf.h..
..Ff.FFf..Ff.Ff.
..Ff.fFf..Fd.Ff.
..FfhFFd.hFd.Ff.
..fFFFd..FFd.fF.
...FFfd.hFdd.Ff.
...fFFd.FFd.FFd.
....FFFdFFdFFd..
....dFFFFFFFd...
.....ddFFFdd....
......ddddd.....
""", dict(h='#ffb0b0', F='#b02a3a', f='#7a1424', d='#4a0a14'), {}),
    'eyestalk': ("""
................
...wWw..........
..wWWWw.........
..wIpIw....wWw..
..wWIWw...wWWWw.
...wWw....wIpIw.
....s.....wWIWw.
....s......wWw..
....Ss......s...
.....s.....s....
.....Ss...Ss....
......s..Ss.....
......Ss.s......
.......Sss......
......ddSdd.....
.....ddddddd....
""", dict(w='#e8c8c0', W='#fff4ee', I='#ffcc20', p='#1a0204', s='#6a1a24', S='#9a2a34', d='#4a0a14'),
        {'I': 254, 'W': 200, 'w': 120}),
    'rib_bones': ("""
................
................
....hbB.........
...hb.....hbB...
..hb.....hb.....
..hb....hb...hbB
.hb.....hb..hb..
.hb....hb...hb..
.hb....hb..hb...
.hb....hb..hb...
.hb....hb..hb...
.hb....hb..hb...
.hb....hb..hb...
.db....db..db...
ddddd.ddddddddd.
................
""", dict(h='#f4ecd6', b='#b8a888', B='#d8ccb0', d='#4a3a2a'), {}),
    'skull_spike': ("""
......hWWh......
.....hWWWWb.....
.....WeWWeb.....
.....WeWWeb.....
.....bWnnWb.....
......tRtR......
.......kK.......
.......kKr......
.......kK.......
.......kKr......
.......kK.......
.......kK.......
.......kK.......
......dkKd......
.....ddkKdd.....
....ddddddddd...
""", dict(h='#fffaf0', W='#e8dcc0', b='#a89878', e='#1a0e0a', n='#3a2a1e', t='#d8ccb0', R='#a0101e', k='#3a2a20', K='#5a4232',
          r='#8a0a18', d='#2a1a14'), {}),
    'fang_cluster': ("""
................
.......h........
......hWb.......
......hWb.......
..h...hWb...h...
..hb..WWWb..Wb..
..hWb.hWWb.hWb..
..WWb.hWWb.WWb..
.hWWbhWWWWbWWb..
.hWWWbWWWWWWWb..
.WWWWWWWWWWWWWb.
.gGGgGGgGGgGGgg.
..gGGGGGGGGGGg..
...gggggggggg...
................
................
""", dict(h='#fffaf0', W='#e4d8bc', b='#9a8a6a', g='#6a1420', G='#a02a36'), {}),
}


def stalagmite_tex(name):
    """The floor twin of a stalactite: the same spike, flipped to rise from the ground."""
    mat = name.split('_')[0]
    if mat != 'flesh':
        im, emit = F.spike_tex(mat + '_stalactite')
        im = im.transpose(Image.FLIP_TOP_BOTTOM)
        return im, [(x, N - 1 - y, e) for x, y, e in emit]
    pal = ramp_rgb(RAMP['flesh'])
    im = Image.new('RGBA', (N, N))
    for y in range(N):
        half = 4.3 * (y / 15.5) ** 0.9 + .3
        x0, x1 = int(round(7.5 - half)), int(round(7.5 + half))
        for x in range(x0, x1 + 1):
            t = (x - x0) / max(1, x1 - x0)
            lvl = 4 if t < .25 else 3 if t < .55 else 2 if t < .8 else 1
            if (y + x) % 5 == 0:
                lvl = max(0, lvl - 1)  # folds
            put_px(im, x, y, pal[lvl])
    for y in range(3, N, 3):
        for x in range(N):
            if im.getpixel((x, y))[3]:
                put_px(im, x, y, '#ffc0c0')  # wet glint on the lit side
                break
    for y in range(5, N):
        put_px(im, 8, y, '#4a0a2e')  # a vessel up the spine
    return im, []


def vine_tex():
    F.VINE_STYLE['sinew_vine'] = dict(s=['#3a0610', '#7a1420', '#c8a898'], node='bulb', n=['#ff5a3a', '#ffd0a0'], xs=[(4, .8), (11, 3.0)])
    return F.vine_tex('sinew_vine')


def carpet_tex(name):
    rng = tex_rng(name)
    im = Image.new('RGBA', (N, N))
    if name == 'blood_splatter':
        ys, xs = np.mgrid[0:N, 0:N]
        n = F.fbm(rng, 3, 2)
        d = np.sqrt((xs - 7.5) ** 2 + ((ys - 8) * 1.15) ** 2)
        body = (d + (n - .5) * 5.5) < 5.2
        body = F.despeckle(body.astype(int), 1).astype(bool)
        for y in range(N):
            for x in range(N):
                if body[y, x]:
                    edge = not (body[(y - 1) % N, x] and body[(y + 1) % N, x] and body[y, (x - 1) % N] and body[y, (x + 1) % N])
                    c = '#a01828' if edge else '#4a0610' if d[y, x] < 2.2 else '#6e0a16'
                    put_px(im, x, y, c, 235)
        for a in range(7):  # droplets flung from the pool
            ang = a * .9 + rng.random() * .5
            rr = 6 + rng.random() * 1.5
            x, y = int(round(7.5 + rr * math.cos(ang))), int(round(8 + rr * math.sin(ang)))
            put_px(im, x, y, '#8a0e1e', 230)
            if a % 2:
                put_px(im, x + (1 if math.cos(ang) > 0 else -1), y, '#6e0a16', 230)
        for x, y in [(5, 6), (6, 6), (9, 9)]:
            put_px(im, x, y, '#e05a62', 240)  # wet highlight
        return im
    b = ramp_rgb(RAMP['bone'])
    if name == 'scattered_bones':
        def bone(x0, y0, ln, dx, dy):
            for i in range(ln):
                x, y = x0 + dx * i, y0 + dy * i
                put_px(im, x, y, b[4])
                put_px(im, x + (dy != 0), y + (dx != 0), b[2])
            for (ex, ey) in ((x0, y0), (x0 + dx * (ln - 1), y0 + dy * (ln - 1))):  # knobbed ends
                put_px(im, ex - dy, ey - dx, b[5])
                put_px(im, ex + dy, ey + dx, b[3])
        bone(2, 3, 6, 1, 0)
        bone(10, 2, 5, 0, 1)
        bone(3, 10, 5, 1, 1)
        bone(11, 11, 4, 1, 0)
        for x, y, c in [(13, 8, b[3]), (14, 8, b[4]), (7, 14, b[3])]:
            put_px(im, x, y, c)
        return im
    rows = ["......hBBh......",
            ".....hBBBBd.....",
            ".....BeBBed.....",
            "......dtTd......",
            ".......B........",
            "....rRRBRRr.....",
            "...r..rBr..r....",
            "..a.rRRBRRr.a...",
            "..a...rBr...a...",
            ".a....pBp....a..",
            ".h...pPPPp...h..",
            "......l..l......",
            ".....l....l.....",
            ".....l....l.....",
            "....l......l....",
            "...ff......ff..."]
    legend = {'h': b[5], 'B': b[4], 'd': b[2], 'e': '#1c120c', 't': b[3], 'T': '#4a3a2a', 'r': b[3], 'R': b[4], 'a': b[3],
              'p': b[2], 'P': b[4], 'l': b[4], 'f': b[3]}
    for y, row in enumerate(rows):
        assert len(row) == 16
        for x, k in enumerate(row):
            if k != '.':
                put_px(im, x, y, legend[k])
    return im


# ==================================================================== output
WRITTEN = []
REVIEW = []  # (texture name, vanilla peer, block id)


def save(name, im, emit=None, frametime=None, smooth=None):
    F.save_tex(name, im, emit, frametime, smooth=smooth)
    return no('block/' + name)


def save_anim_glow(name, frames, frametime, threshold=150):
    """Animated texture plus an animated full-bright overlay of its hottest pixels."""
    F.save_anim(name, [f[0] for f in frames], [f[1] for f in frames], frametime)
    gl = Image.new('RGBA', (N, N * len(frames)))
    ge = []
    for i, (im, emit) in enumerate(frames):
        for x, y, e in emit:
            if e >= threshold:
                gl.putpixel((x, y + i * N), im.getpixel((x, y)))
                ge.append((x, y + i * N, e))
    F.save_tex(name + '_glow', gl, ge, frametime)
    return no('block/' + name), no('block/' + name + '_glow')


def cube_all(id, tex, glow=None, render='minecraft:solid'):
    if glow or render != 'minecraft:solid':
        return F.cube(tex, glow=glow, render=render)
    return {'parent': 'minecraft:block/cube_all', 'textures': {'all': tex}}


def pillar(id, side, end, glow_side=None, glow_end=None, loot=True):
    """Axis block: cube_column models, or element models with a full-bright overlay rotated like logs."""
    if glow_side or glow_end:
        F.model(id, F.cube({'up': end, 'down': end, 'north': side, 'south': side, 'west': side, 'east': side},
                           glow={'up': glow_end, 'down': glow_end, 'north': glow_side, 'south': glow_side, 'west': glow_side, 'east': glow_side}))
        F.state(id, {'variants': {'axis=x': {'model': no('block/' + id), 'x': 90, 'y': 90}, 'axis=y': {'model': no('block/' + id)},
                                  'axis=z': {'model': no('block/' + id), 'x': 90}}})
    else:
        F.model(id, {'parent': 'minecraft:block/cube_column', 'textures': {'end': end, 'side': side}})
        F.model(id + '_horizontal', {'parent': 'minecraft:block/cube_column_horizontal', 'textures': {'end': end, 'side': side}})
        F.state(id, {'variants': {'axis=x': {'model': no('block/' + id + '_horizontal'), 'x': 90, 'y': 90},
                                  'axis=y': {'model': no('block/' + id)}, 'axis=z': {'model': no('block/' + id + '_horizontal'), 'x': 90}}})
    F.item_def(id, no('block/' + id))
    if loot:
        F.loot_self(id)


def silk_or(id, other):
    """Silk touch keeps the block, otherwise it drops `other` (sod -> loam, slate -> cobbled)."""
    F.loot_table(id, [{'rolls': 1.0, 'bonus_rolls': 0.0, 'entries': [{'type': 'minecraft:alternatives', 'children': [
        {'type': 'minecraft:item', 'name': no(id), 'conditions': [F.SILK]},
        {'type': 'minecraft:item', 'name': no(other), 'conditions': [{'condition': 'minecraft:survives_explosion'}]}]}]}])


def silk_only(id):
    F.loot_table(id, [{'rolls': 1.0, 'bonus_rolls': 0.0, 'entries': [{'type': 'minecraft:item', 'name': no(id), 'conditions': [F.SILK]}]}])


def ore_loot(id, item):
    F.loot_table(id, [{'rolls': 1.0, 'bonus_rolls': 0.0, 'entries': [{'type': 'minecraft:alternatives', 'children': [
        {'type': 'minecraft:item', 'name': no(id), 'conditions': [F.SILK]},
        {'type': 'minecraft:item', 'name': 'minecraft:' + item, 'functions': [
            {'function': 'minecraft:apply_bonus', 'enchantment': 'minecraft:fortune', 'formula': 'minecraft:ore_drops'},
            {'function': 'minecraft:explosion_decay'}]}]}]}])


def fang_loot(id):
    F.loot_table(id, [{'rolls': 1.0, 'bonus_rolls': 0.0, 'entries': [{'type': 'minecraft:alternatives', 'children': [
        {'type': 'minecraft:item', 'name': no(id), 'conditions': [F.SILK]},
        {'type': 'minecraft:item', 'name': 'minecraft:bone', 'functions': [
            {'function': 'minecraft:set_count', 'add': False, 'count': {'type': 'minecraft:uniform', 'min': 1.0, 'max': 3.0}},
            {'function': 'minecraft:explosion_decay'}]}]}]}])


def snow_layer_loot(id):
    fns = [{'function': 'minecraft:set_count', 'add': False, 'count': float(n), 'conditions': [
        {'condition': 'minecraft:block_state_property', 'block': no(id), 'properties': {'layers': str(n)}}]} for n in range(1, 9)]
    F.loot_table(id, [{'rolls': 1.0, 'bonus_rolls': 0.0, 'entries': [{'type': 'minecraft:item', 'name': no(id), 'functions': fns + [
        {'function': 'minecraft:explosion_decay'}]}]}])


def facing_state(id):
    m = no('block/' + id)
    return {'variants': {
        'facing=down': {'model': m, 'x': 180}, 'facing=east': {'model': m, 'x': 90, 'y': 90}, 'facing=north': {'model': m, 'x': 90},
        'facing=south': {'model': m, 'x': 90, 'y': 180}, 'facing=up': {'model': m}, 'facing=west': {'model': m, 'x': 90, 'y': 270}}}


def thin_model(tex, render):
    """Carpet-thin cover drawn on its top and bottom only (the art is cut out)."""
    return {'parent': 'minecraft:block/thin_block', 'render_type': render, 'ambientocclusion': False,
            'textures': {'particle': tex, 'cover': tex},
            'elements': [{'from': [0, 0, 0], 'to': [16, 1, 16], 'faces': {
                'down': {'uv': [0, 0, 16, 16], 'texture': '#cover', 'cullface': 'down'}, 'up': {'uv': [0, 0, 16, 16], 'texture': '#cover'}}}]}


# Vanilla block each one replaces in Gehena: the gallery shows them side by side.
PEER = {
    'thorn_sod': 'grass_block_top', 'thorn_sod_side': 'grass_block_side', 'rose_loam': 'dirt',
    'gravemoss_sod': 'podzol_top', 'gravemoss_sod_side': 'podzol_side', 'grave_loam': 'coarse_dirt',
    'pale_sod': 'grass_block_snow', 'pale_sod_side': 'grass_block_snow', 'pale_loam': 'dirt',
    'glimmer_sod': 'pale_moss_block', 'glimmer_sod_side': 'grass_block_side', 'silver_loam': 'clay',
    'cinder_sod': 'mycelium_top', 'cinder_sod_side': 'mycelium_side', 'char_loam': 'coarse_dirt',
    'gore_sod': 'crimson_nylium', 'gore_sod_side': 'crimson_nylium_side', 'charnel_loam': 'rooted_dirt',
    'blood_sand': 'red_sand', 'bone_sand': 'sand', 'ash_sand': 'soul_sand', 'salt_sand': 'light_gray_concrete_powder', 'dune_sand': 'sand',
    'ember_gravel': 'gravel', 'rime_snow_block': 'snow', 'rime_snow': 'snow', 'sorrow_ice': 'ice', 'packed_sorrow_ice': 'packed_ice',
    'wailing_ice': 'blue_ice', 'abyssal_slate': 'deepslate', 'abyssal_slate_top': 'deepslate_top', 'cobbled_abyssal_slate': 'cobbled_deepslate',
    'gloomglass': 'obsidian', 'weeping_gloomglass': 'crying_obsidian', 'ashen_basalt': 'basalt_side', 'ashen_basalt_top': 'basalt_top',
    'polished_ashen_basalt': 'polished_basalt_side', 'polished_ashen_basalt_top': 'polished_basalt_top', 'smooth_ashen_basalt': 'smooth_basalt',
    'nightstone': 'blackstone', 'polished_nightstone': 'polished_blackstone', 'gilded_nightstone': 'gilded_blackstone', 'ember_magma': 'magma',
    'blood_mud': 'mud', 'lumen_stem': 'mushroom_stem', 'lumen_stem_top': 'mushroom_block_inside',
    'vein_crystal_block': 'shroomlight', 'pale_crystal_block': 'amethyst_block', 'rime_crystal_block': 'blue_ice', 'ember_crystal_block': 'shroomlight',
    'void_crystal_block': 'crying_obsidian', 'flesh_block': 'nether_wart_block', 'veined_flesh': 'nether_wart_block', 'pustule_block': 'shroomlight',
    'marrow_block': 'dripstone_block', 'skull_pile': 'bone_block_side', 'sinew_block': 'crimson_stem', 'sinew_block_top': 'crimson_stem_top',
    'bone_mass': 'bone_block_side', 'bone_mass_top': 'bone_block_top', 'vertebra_block': 'bone_block_side', 'vertebra_block_top': 'bone_block_top',
    'flesh_growth': 'crimson_roots', 'eyestalk': 'crimson_fungus', 'rib_bones': 'dead_bush', 'skull_spike': 'pointed_dripstone_up_tip',
    'sinew_vine': 'weeping_vines_plant', 'fang_cluster': 'amethyst_cluster', 'blood_splatter': 'red_wool', 'scattered_bones': 'bone_block_side',
    'skeleton_remains': 'bone_block_top', 'bloodbell': 'poppy', 'wisp_lily': 'lily_of_the_valley', 'marrowlight': 'torchflower',
    'rime_bloom': 'blue_orchid', 'void_orchid': 'allium', 'salt_lantern': 'azure_bluet', 'clotbloom': 'red_tulip',
    'blood_stalagmite': 'pointed_dripstone_up_tip', 'bone_stalagmite': 'pointed_dripstone_up_tip', 'ice_stalagmite': 'pointed_dripstone_up_tip',
    'obsidian_stalagmite': 'pointed_dripstone_up_tip', 'flesh_stalagmite': 'pointed_dripstone_up_tip',
    'abyssal_coal_ore': 'deepslate_coal_ore', 'abyssal_iron_ore': 'deepslate_iron_ore', 'abyssal_gold_ore': 'deepslate_gold_ore',
    'abyssal_diamond_ore': 'deepslate_diamond_ore',
}
IDS = []


def shown(tex, id):
    REVIEW.append((tex, PEER.get(tex, 'stone'), id))


def build():
    # ---- soils
    for sod, loam in zip(SODS, LOAMS):
        lim, lemit = loam_tex(loam)
        save(loam, lim, lemit)
        tim, temit = sod_top_tex(sod)
        save(sod, tim, temit)
        sim, semit = sod_side_tex(sod, tim, lim, temit)
        save(sod + '_side', sim, semit)
        lt, tt, st = no('block/' + loam), no('block/' + sod), no('block/' + sod + '_side')
        lglow = F.glow_overlay(loam, lim, lemit, 150) if lemit and any(e >= 150 for _, _, e in lemit) else None
        F.simple_block(loam, cube_all(loam, lt, lglow))
        faces = {'up': tt, 'down': lt, 'north': st, 'south': st, 'west': st, 'east': st}
        tglow = F.glow_overlay(sod, tim, temit, 150) if temit else None
        sglow = F.glow_overlay(sod + '_side', sim, semit, 150) if semit else None
        glow = {'up': tglow, 'down': lglow, 'north': sglow, 'south': sglow, 'west': sglow, 'east': sglow} if (tglow or sglow) else None
        F.simple_block(sod, F.cube(faces, glow=glow) if glow else {'parent': 'minecraft:block/cube_bottom_top', 'textures': {
            'top': tt, 'bottom': lt, 'side': st}}, loot=False)
        silk_or(sod, loam)
        F.btag('minecraft:mineable/shovel', sod, loam)
        for t in ('dirt', 'animals_spawnable_on', 'rabbits_spawnable_on', 'foxes_spawnable_on', 'wolves_spawnable_on', 'supports_vegetation'):
            F.btag('minecraft:' + t, sod, loam) if t in ('dirt', 'supports_vegetation') else F.btag('minecraft:' + t, sod)
        F.itag('minecraft:dirt', sod, loam)
        F.name(sod)
        F.name(loam)
        IDS.extend([sod, loam])
        shown(sod, sod)
        shown(sod + '_side', sod)
        shown(loam, loam)
    F.btag('minecraft:frogs_spawnable_on', 'gravemoss_sod', 'grave_loam', 'blood_mud')
    # ---- sands and gravel
    for s in SANDS:
        im, emit = sand_tex(s)
        save(s, im, emit)
        t = no('block/' + s)
        F.simple_block(s, cube_all(s, t, F.glow_overlay(s, im, emit, 150) if emit else None))
        F.btag('minecraft:mineable/shovel', s)
        if s != 'ember_gravel':
            F.btag('minecraft:sand', s)
            F.itag('minecraft:sand', s)
        F.btag('minecraft:enderman_holdable', s)
        F.name(s)
        IDS.append(s)
        shown(s, s)
    F.btag('minecraft:soul_fire_base_blocks', 'ash_sand')
    F.btag('minecraft:soul_speed_blocks', 'ash_sand')
    F.btag('minecraft:rabbits_spawnable_on', 'bone_sand', 'dune_sand', 'salt_sand')
    # ---- frost
    im, _ = snow_tex('rime_snow_block')
    t = save('rime_snow_block', im)
    F.simple_block('rime_snow_block', cube_all('rime_snow_block', t))
    for n in range(1, 8):
        F.model(f'rime_snow_height{n * 2}', {'parent': f'minecraft:block/snow_height{n * 2}', 'textures': {'particle': t, 'texture': t}})
    F.state('rime_snow', {'variants': {**{f'layers={n}': {'model': no(f'block/rime_snow_height{n * 2}')} for n in range(1, 8)},
                                       'layers=8': {'model': no('block/rime_snow_block')}}})
    F.item_def('rime_snow', no('block/rime_snow_height2'))
    snow_layer_loot('rime_snow')
    shown('rime_snow_block', 'rime_snow_block')
    for i in ('sorrow_ice', 'packed_sorrow_ice', 'wailing_ice'):
        im, emit = ice_tex(i)
        t = save(i, im, emit, smooth=235)
        if i == 'sorrow_ice':
            F.simple_block(i, {'parent': 'minecraft:block/cube_all', 'render_type': 'minecraft:translucent', 'textures': {'all': t}}, loot=False)
            silk_only(i)
        else:
            F.simple_block(i, cube_all(i, t, F.glow_overlay(i, im, emit, 150) if emit else None))
        F.btag('minecraft:mineable/pickaxe', i)
        F.btag('minecraft:ice', i)
        shown(i, i)
    F.btag('minecraft:mineable/shovel', 'rime_snow_block', 'rime_snow')
    F.btag('minecraft:snow', 'rime_snow_block', 'rime_snow')
    F.btag('minecraft:goats_spawnable_on', 'rime_snow_block', 'rime_snow', 'packed_sorrow_ice')
    F.btag('minecraft:wolves_spawnable_on', 'rime_snow_block', 'rime_snow')
    F.btag('minecraft:foxes_spawnable_on', 'rime_snow_block', 'rime_snow')
    F.btag('minecraft:rabbits_spawnable_on', 'rime_snow_block', 'rime_snow')
    F.btag('minecraft:polar_bears_spawnable_on_alternate', 'rime_snow_block', 'packed_sorrow_ice')
    for i in FROST:
        F.name(i)
        IDS.append(i)
    # ---- rock
    side, top, cob = abyssal_tex('side'), abyssal_tex('top'), abyssal_tex('cobbled')
    pillar('abyssal_slate', save('abyssal_slate', side), save('abyssal_slate_top', top), loot=False)
    silk_or('abyssal_slate', 'cobbled_abyssal_slate')
    F.simple_block('cobbled_abyssal_slate', cube_all('cobbled_abyssal_slate', save('cobbled_abyssal_slate', cob)))
    shown('abyssal_slate', 'abyssal_slate')
    shown('abyssal_slate_top', 'abyssal_slate')
    shown('cobbled_abyssal_slate', 'cobbled_abyssal_slate')
    for w in (False, True):
        id = 'weeping_gloomglass' if w else 'gloomglass'
        im, emit = gloomglass_tex(w)
        t = save(id, im, emit, smooth=245)
        F.simple_block(id, cube_all(id, t, F.glow_overlay(id, im, emit, 150) if emit else None))
        F.btag('minecraft:needs_diamond_tool', id)
        F.btag('minecraft:dragon_immune', id)
        F.btag('minecraft:wither_immune', id)
        shown(id, id)
    for k in ('', 'polished_'):
        id = k + 'ashen_basalt'
        pillar(id, save(id, basalt_tex(k or 'raw', 'side')), save(id + '_top', basalt_tex(k or 'raw', 'top')))
        shown(id, id)
        shown(id + '_top', id)
    F.simple_block('smooth_ashen_basalt', cube_all('smooth_ashen_basalt', save('smooth_ashen_basalt', basalt_tex('smooth', 'side'))))
    shown('smooth_ashen_basalt', 'smooth_ashen_basalt')
    for k in ('', 'polished_', 'gilded_'):
        id = k + 'nightstone'
        im, _ = nightstone_tex(k[:-1] or 'raw')
        F.simple_block(id, cube_all(id, save(id, im)))
        shown(id, id)
    tex, glow = save_anim_glow('ember_magma', magma_frames(6), 8, 150)
    F.simple_block('ember_magma', F.cube(tex, glow=glow))
    shown('ember_magma', 'ember_magma')
    F.simple_block('blood_mud', cube_all('blood_mud', save('blood_mud', mud_tex())))
    shown('blood_mud', 'blood_mud')
    sim, semit = stem_tex('side')
    tim, temit = stem_tex('top')
    pillar('lumen_stem', save('lumen_stem', sim, semit), save('lumen_stem_top', tim, temit),
           F.glow_overlay('lumen_stem', sim, semit, 150), F.glow_overlay('lumen_stem_top', tim, temit, 150))
    shown('lumen_stem', 'lumen_stem')
    shown('lumen_stem_top', 'lumen_stem')
    F.btag('minecraft:mineable/pickaxe', *[r for r in ROCKS if r not in ('blood_mud', 'lumen_stem')])
    F.btag('minecraft:mineable/shovel', 'blood_mud')
    F.btag('minecraft:mineable/axe', 'lumen_stem')
    F.btag('minecraft:infiniburn_overworld', 'ember_magma')
    F.itag('minecraft:stone_crafting_materials', 'cobbled_abyssal_slate', 'nightstone')
    F.itag('minecraft:stone_tool_materials', 'cobbled_abyssal_slate', 'nightstone')
    for r in ROCKS:
        F.name(r)
        IDS.append(r)
    # ---- crystal blocks
    for c in CRYSTAL_BLOCKS:
        im, emit = crystal_block_tex(c)
        t = save(c, im, emit, smooth=235)
        F.simple_block(c, cube_all(c, t, F.glow_overlay(c, im, emit, 200)))
        F.btag('minecraft:mineable/pickaxe', c)
        F.btag('minecraft:crystal_sound_blocks', c)
        F.name(c)
        IDS.append(c)
        shown(c, c)
    # ---- flesh and bone
    for f in FLESH:
        if f in ('sinew_block', 'bone_mass', 'vertebra_block'):
            fn = {'sinew_block': sinew_tex, 'bone_mass': bone_mass_tex, 'vertebra_block': vertebra_tex}[f]
            pillar(f, save(f, fn('side')), save(f + '_top', fn('top')))
            shown(f, f)
            shown(f + '_top', f)
        elif f == 'pustule_block':
            tex, glow = save_anim_glow(f, [flesh_tex(f, i, 8) for i in range(8)], 5, 190)
            F.simple_block(f, F.cube(tex, glow=glow))
            shown(f, f)
        else:
            im, emit = flesh_tex(f)
            t = save(f, im, emit, smooth=200 if 'flesh' in f else None)
            F.simple_block(f, cube_all(f, t, F.glow_overlay(f, im, emit, 170) if emit else None))
            shown(f, f)
        F.name(f)
        IDS.append(f)
    F.btag('minecraft:mineable/hoe', 'flesh_block', 'veined_flesh', 'pustule_block', 'sinew_block')
    F.btag('minecraft:mineable/pickaxe', 'marrow_block', 'skull_pile', 'bone_mass', 'vertebra_block')
    # ---- sprites: gore plants, glow plants, the fang cluster
    for p in GORE_PLANTS + GLOW_PLANTS + GORE_CLUSTERS:
        rows, legend, glow = SPRITES[p]
        im, lines = grid(rows, legend)
        emit = emit_of(lines, glow) or None
        t = save(p, im, emit)
        if p in GORE_CLUSTERS:
            F.model(p, F.cross(t))
            F.state(p, facing_state(p))
            fang_loot(p)
            F.btag('minecraft:mineable/pickaxe', p)
        else:
            F.simple_block(p, F.cross(t, F.glow_overlay(p, im, emit, 150) if emit else None), loot=False)
            F.loot_self(p)
            F.btag('minecraft:replaceable_by_trees', p)
            F.btag('minecraft:sword_efficient', p)
            if p in ('rib_bones', 'skull_spike'):
                F.btag('minecraft:mineable/pickaxe', p)
        F.flat_item(p, t)
        F.name(p)
        IDS.append(p)
        shown(p, p)
    for v in GORE_VINES:
        im, emit = vine_tex()
        t = save(v, im, emit)
        F.simple_block(v, F.cross(t, F.glow_overlay(v, im, emit, 120)), loot=False)
        F.loot_shears(v)
        F.flat_item(v, t)
        F.btag('minecraft:climbable', v)
        F.btag('minecraft:replaceable_by_trees', v)
        F.btag('minecraft:mineable/hoe', v)
        F.name(v)
        IDS.append(v)
        shown(v, v)
    for s in STALAGMITES:
        im, emit = stalagmite_tex(s)
        t = save(s, im, emit or None, smooth=220 if s.startswith(('ice', 'obsidian')) else None)
        F.simple_block(s, F.cross(t, F.glow_overlay(s, im, emit, 150) if emit else None))
        F.flat_item(s, t)
        F.btag('minecraft:mineable/pickaxe', s)
        F.name(s)
        IDS.append(s)
        shown(s, s)
    for c in CARPETS:
        im = carpet_tex(c)
        t = save(c, im)
        F.simple_block(c, thin_model(t, 'minecraft:translucent' if c.startswith('blood') else 'minecraft:cutout'))
        F.flat_item(c, t)
        F.btag('minecraft:replaceable_by_trees', c)
        F.name(c)
        IDS.append(c)
        shown(c, c)
    # ---- ores
    for ore, item in zip(DEEP_ORES, DEEP_ORE_DROPS):
        F.simple_block(ore, cube_all(ore, save(ore, ore_tex(ore))), loot=False)
        ore_loot(ore, item)
        F.btag('minecraft:mineable/pickaxe', ore)
        kind = ore.split('_')[1]
        F.btag('minecraft:' + kind + '_ores', ore)
        F.itag('minecraft:' + kind + '_ores', ore)
        F.btag('minecraft:needs_iron_tool' if kind in ('gold', 'diamond') else 'minecraft:needs_stone_tool', ore) if kind != 'coal' else None
        F.name(ore)
        IDS.append(ore)
        shown(ore, ore)


def recipes():
    R = {}

    def r(id, ingredients, count, file=None):
        R[file or id] = {'type': 'minecraft:crafting_shapeless', 'category': 'building',
                         'ingredients': [i if ':' in i else 'noctis:' + i for i in ingredients], 'result': {'id': no(id), 'count': count}}
    r('polished_ashen_basalt', ['ashen_basalt'] * 4, 4)
    r('polished_nightstone', ['nightstone'] * 4, 4)
    r('packed_sorrow_ice', ['sorrow_ice'] * 9, 1)
    r('wailing_ice', ['packed_sorrow_ice'] * 9, 1)
    r('rime_snow', ['rime_snow_block'] * 3, 6)
    r('flesh_block', ['minecraft:rotten_flesh'] * 9, 1)
    r('bone_mass', ['minecraft:bone'] * 9, 1, file='bone_mass_from_bones')
    r('skull_pile', ['bone_mass', 'minecraft:skeleton_skull'], 2)
    for c in CRYSTAL_BLOCKS:
        r(c, [c.replace('_block', '')] * 4, 1)
    ours = {p.stem for p in (A / 'items').glob('*.json')}
    for k, v in R.items():
        for i in v['ingredients']:
            ns, path = i.split(':')
            assert ns == 'minecraft' or path in ours, (k, i)
        F.put(D / 'recipe' / (k + '.json'), v)
    return len(R)


def write_all():
    build()
    n = recipes()
    F.merge_tags('block', F.BTAGS)
    F.merge_tags('item', F.ITAGS)
    for l in ('en_us', 'pt_br'):  # read-modify-write right before writing: never clobber other keys
        p = A / 'lang' / (l + '.json')
        d = json.loads(p.read_text(encoding='utf8'))
        added = {k: v for k, v in F.LANG.items() if k not in d}
        if added:
            d.update(added)
            p.write_text(json.dumps(d, indent=2, ensure_ascii=False) + '\n', encoding='utf8')
    return n


# ==================================================================== review and gallery (only with --review)
def vanilla(name):
    with zipfile.ZipFile(F.JAR) as z:
        try:
            im = Image.open(io.BytesIO(z.read(f'assets/minecraft/textures/block/{name}.png'))).convert('RGBA')
        except KeyError:
            im = Image.open(io.BytesIO(z.read('assets/minecraft/textures/block/stone.png'))).convert('RGBA')
    return im.crop((0, 0, 16, 16))


def ours(name):
    return Image.open(F.TEX / 'block' / (name + '.png')).convert('RGBA').crop((0, 0, 16, 16))


def tile(im, n=4):
    out = Image.new('RGBA', (16 * n, 16 * n))
    for i in range(n):
        for j in range(n):
            out.paste(im, (i * 16, j * 16))
    return out


def on_bg(im, bg=(70, 66, 74, 255)):
    out = Image.new('RGBA', im.size, bg)
    out.alpha_composite(im)
    return out


def review_sheets(out_dir):
    """8x beside the vanilla peer, then tiled 4x4 at 2x and at 1x (ours above vanilla): seams, grain and
    readability at a distance."""
    row_h, W = 8 * 16 + 20, 470
    per = 16
    for page in range(0, len(REVIEW), per):
        items = REVIEW[page:page + per]
        out = Image.new('RGBA', (W * 2, ((len(items) + 1) // 2) * row_h + 8), (139, 139, 139, 255))
        d = ImageDraw.Draw(out)
        for i, (name, peer, id) in enumerate(items):
            x0, y0 = (i % 2) * W, (i // 2) * row_h
            im, van = on_bg(ours(name)), on_bg(vanilla(peer))
            out.alpha_composite(im.resize((128, 128), Image.NEAREST), (x0 + 4, y0 + 4))
            out.alpha_composite(van.resize((128, 128), Image.NEAREST), (x0 + 136, y0 + 4))
            out.alpha_composite(tile(im, 4).resize((128, 128), Image.NEAREST), (x0 + 268, y0 + 4))
            out.alpha_composite(tile(im, 4), (x0 + 400, y0 + 4))
            out.alpha_composite(tile(van, 4), (x0 + 400, y0 + 68))
            d.text((x0 + 4, y0 + 134), f'{name}  |  vanilla {peer}', fill=(20, 20, 20))
        out.save(Path(out_dir) / f'ground-{page // per:02d}.png')


GROUPS = [
    ('Soils: turf, side and loam (replace grass, podzol, mycelium, nylium, dirt, coarse dirt, clay)', lambda n: n.endswith(('_sod', '_sod_side', '_loam'))),
    ('Loose ground (replace sand, red sand, soul sand, concrete powder, gravel)', lambda n: n in SANDS),
    ('Frost (replace snow, ice, packed ice, blue ice)', lambda n: n in FROST or n == 'rime_snow_block'),
    ('Rock (replace deepslate, obsidian, basalt, blackstone, magma, mud, mushroom stem)', lambda n: any(n.startswith(r) for r in ROCKS)),
    ('Crystal blocks (replace amethyst, shroomlight, froglight)', lambda n: n in CRYSTAL_BLOCKS),
    ('Flesh and bone (replace nether wart, bone block)', lambda n: any(n.startswith(f) for f in FLESH)),
    ('Gore dressing, luminous plants, fangs, stalagmites', lambda n: n in GORE_PLANTS + GORE_VINES + GORE_CLUSTERS + CARPETS + GLOW_PLANTS + STALAGMITES),
    ('Abyssal ores (replace deepslate ores; drop the vanilla resource)', lambda n: n in DEEP_ORES),
]


def gallery(path):
    """Every new texture labelled, next to the vanilla texture it replaces: 4x, then 4x4 tiles at 1x."""
    cell_w, cell_h, cols = 360, 98, 4
    rows = []
    used = set()
    for title, test in GROUPS:
        items = [it for it in REVIEW if test(it[0]) and it[0] not in used]
        used.update(it[0] for it in items)
        rows.append((title, items))
    H = 40 + sum(26 + ((len(items) + cols - 1) // cols) * cell_h for _, items in rows)
    out = Image.new('RGBA', (cols * cell_w + 20, H), (30, 26, 34, 255))
    d = ImageDraw.Draw(out)
    d.text((12, 12), 'Gehena ground pass (Noctis 0.3): each block at 4x beside the vanilla block it replaces, then both tiled 4x4 at 1x. '
           'Left pair: Gehena | vanilla.', fill=(255, 220, 170))
    y = 36
    for title, items in rows:
        d.rectangle([8, y, out.width - 8, y + 20], fill=(110, 20, 40))
        d.text((14, y + 4), title, fill=(255, 255, 255))
        y += 26
        for i, (name, peer, id) in enumerate(items):
            x0, y0 = 10 + (i % cols) * cell_w, y + (i // cols) * cell_h
            im, van = on_bg(ours(name)), on_bg(vanilla(peer))
            out.alpha_composite(im.resize((64, 64), Image.NEAREST), (x0, y0))
            out.alpha_composite(van.resize((64, 64), Image.NEAREST), (x0 + 68, y0))
            out.alpha_composite(tile(im, 4), (x0 + 142, y0))
            out.alpha_composite(tile(van, 4), (x0 + 210, y0))
            d.text((x0, y0 + 68), name, fill=(240, 230, 220))
            d.text((x0, y0 + 80), 'vs ' + peer, fill=(170, 160, 170))
        y += ((len(items) + cols - 1) // cols) * cell_h
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    out.save(path)


def main():
    n = write_all()
    if '--review' in sys.argv:
        out = Path(sys.argv[sys.argv.index('--review') + 1])
        out.mkdir(parents=True, exist_ok=True)
        review_sheets(out)
        gallery(ROOT / 'docs/gallery/gehena-blocks-0.3.png')
    print(f'gehena ground ok: {len(IDS)} blocks, {n} recipes, {len(REVIEW)} textures reviewed')


if __name__ == '__main__':
    main()
