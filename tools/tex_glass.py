"""Faction glass, round four (19/12/2026): stained glass, pane edges and lantern glass drawn the way vanilla's glass is.

Vanilla stained glass is one flat colour in RGB: its look (a frame, a diagonal gleam) lives in the alpha channel (the comparative measured tones 3,
span 0.3, contrast 0.3 for the pool).  The old faction windows were 20 colour illustrations with a dotted frame.  Now:

    <faction>_stained_glass       one tinted field (the old face's median colour), alpha 172, a one pixel lit frame (alpha 205), two diagonal gleams
                                  at the upper left and lower right (lighter, alpha 235) and the faction emblem from the centre of the old art cut to
                                  three levels (darker, field, lighter by 22 to 28 luminance) with its single pixels removed
    <faction>_stained_glass_pane_top   vanilla's pane edge: a two pixel strip (columns 7 and 8, the only part the pane model reads) with a lit column
    <faction>_lantern_glass       a warm field of five close tones that swells toward the centre, a lit rim, the old art's brightest pixels as the symbol
                                  (kept lit, they are what the lantern shows), emission files untouched

The old faces are kept in tools/glass_src/ so the script is repeatable.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex_paint as P
import tex_stone as S

ROOT = Path(__file__).resolve().parents[1]
SRC = Path(__file__).with_name("glass_src")
FACTIONS = ["arcanum", "bjorn", "bloodmaw", "dawn", "draugr", "frost", "gunwarden", "lilin", "moonhowl", "nightblade", "strigoi", "thornhide", "vesper"]


# Vanilla's alpha: field 102 (40 percent), frame 163, gleam 155.  Round four had 172 to 238 and the windows read as opaque blocks in the game (round five).
A_FIELD, A_FRAME, A_GLEAM, A_EMBLEM = 104, 163, 156, 150


def lum(a):
    return a[..., 0] * .299 + a[..., 1] * .587 + a[..., 2] * .114


def old(name):
    return np.asarray(Image.open(SRC / f"{name}.png").convert("RGBA")).astype(float)


def despeckle(lv):
    """A pixel with no 4-neighbour of its own level takes the most common neighbour level (clusters only)."""
    out = lv.copy()
    for y in range(16):
        for x in range(16):
            ns = [lv[yy, xx] for xx, yy in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)) if 0 <= xx < 16 and 0 <= yy < 16]
            if lv[y, x] not in ns:
                out[y, x] = max(set(ns), key=ns.count)
    return out


def tint(c, d):
    c = np.asarray(c, float)
    return np.clip(c + d * np.array([1.0, 1.0, 1.0]) * (c.max() / 255 * .5 + .5), 0, 255)


def stained(name):
    a = old(f"{name}_stained_glass")
    rgb = a[..., :3]
    L = lum(rgb)
    flat = rgb.reshape(-1, 3)
    chroma = (flat.max(axis=1) - flat.min(axis=1)) * (L.ravel() + 40)
    field = flat[np.argsort(chroma)[-40:]].mean(axis=0)  # the face's own most saturated colour: the tint of this faction's glass
    f = lum(field[None, :])[0]
    sat = (field.max() - field.min()) / max(field.max(), 1)
    if sat < .5:  # vanilla's dyes sit at saturation 0.5 to 0.88 (grey is the only dull one); a dull faction tint gets pushed out so it still tints the light
        field = f + (field - f) * min(1.9, .5 / max(sat, .05))
    field = np.clip(field * (118 / max(lum(field[None, :])[0], 1)), 0, 255)  # vanilla's 16 dyes run from luminance 80 (red, blue) to 209 (yellow), median 118; the look comes from the alpha blend
    crop = L[3:13, 3:13]
    lv = np.zeros((10, 10), int)
    lv[crop >= np.percentile(crop, 72)] = 1
    lv = despeckle(np.pad(lv, 3))[3:13, 3:13]
    for y in range(10):  # a drop shadow to the lower right: the emblem is cut into the glass
        for x in range(10):
            if lv[y, x] == 1:
                for dx, dy in ((1, 0), (0, 1), (1, 1)):
                    if y + dy < 10 and x + dx < 10 and lv[y + dy, x + dx] == 0:
                        lv[y + dy, x + dx] = -1
    out = np.zeros((16, 16, 4), np.uint8)
    out[..., :3] = field.astype(np.uint8)
    out[..., 3] = A_FIELD
    lit, dark = tint(field, 17), tint(field, -19)
    for y in range(16):
        for x in range(16):
            if x in (0, 15) or y in (0, 15):
                out[y, x, 3] = A_FRAME  # the frame lives in the alpha channel, as vanilla's does
    for (x, y) in ((2, 5), (3, 4), (4, 3), (11, 12), (12, 11), (13, 10)):  # the gleams
        out[y, x, 3] = A_GLEAM
    for y in range(10):
        for x in range(10):
            if lv[y, x]:
                out[y + 3, x + 3, :3] = (lit if lv[y, x] > 0 else dark).astype(np.uint8)
                out[y + 3, x + 3, 3] = A_EMBLEM if lv[y, x] > 0 else A_EMBLEM - 12
    return out, field


def pane_top(name):
    field = stained(name)[1]
    out = np.zeros((16, 16, 4), np.uint8)
    for y in range(16):
        out[y, 7:9, :3] = field.astype(np.uint8)
        out[y, 7, 3] = 235
        out[y, 8, 3] = 200
    return out


def lantern(name):
    a = old(f"{name}_lantern_glass")
    L = lum(a[..., :3])
    cols = a[..., :3].reshape(-1, 3)
    order = np.argsort(L.ravel())
    key = [cols[order[int(q * 255)]] for q in (.12, .5, .88)]
    pl = S.pal([int(L.ravel()[order[int(q * 255)]]) for q in (.0, .12, .3, .5, .7, .88, .98)], *[("#%02x%02x%02x" % tuple(int(v) for v in k)) for k in key], sat=1.0)
    sym = L >= np.percentile(L, 88)
    sym = despeckle(sym.astype(int)).astype(bool)
    tgt = np.zeros((16, 16))
    fx = {}
    for y in range(16):
        for x in range(16):
            d = (((x - 7.5) ** 2 + (y - 7.5) ** 2) ** .5) / 9.0
            tgt[y, x] = 1.6 + 2.6 * (1 - min(d, 1)) - .6 * ((x + y) / 30.0)
            if x in (0, 15) or y in (0, 15):
                fx[(x, y)] = 0 if (x == 15 or y == 15) else 3
            elif sym[y, x]:
                fx[(x, y)] = 6
    k = P.paint_fast(7, .6, .6, sum(map(ord, name)), temp=1.6, bias=P.target_bias(tgt, 1.0, 7), fixed=fx)
    return P.colour(k, pl)


def sorrow_ice():
    """Sorrow ice is drawn in tex_organic; vanilla's ice is RGBA with alpha 190 on every pixel, ours was alpha 255 under a translucent render type and read as a solid block (round six)."""
    import tex_organic
    res = tex_organic.SPECS["sorrow_ice"]()
    rgb, emit = res if isinstance(res, tuple) else (res, [])
    rgb = np.asarray(rgb, np.uint8)
    return np.dstack([rgb[..., :3], np.full((16, 16), 190, np.uint8)]), emit


def build_all():
    SP = {"sorrow_ice": sorrow_ice}
    for f in FACTIONS + ["grave"]:
        if (SRC / f"{f}_stained_glass.png").exists():
            SP[f"{f}_stained_glass"] = (lambda f=f: (stained(f)[0], None))
            SP[f"{f}_stained_glass_pane_top"] = (lambda f=f: (pane_top(f), None))
    for f in FACTIONS:
        SP[f"{f}_lantern_glass"] = (lambda f=f: (lantern(f), None))
    return SP


SPECS = build_all()
