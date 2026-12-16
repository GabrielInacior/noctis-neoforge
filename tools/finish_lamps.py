"""Living lamps (glow fungi and bulbs), candle wax and the two tile faces of the final block pass.

The old fungus/bulb faces were a 4 px cell pattern with hot single pixels (isolated-pixel share 0.5). Vanilla's glowstone is one calm bright mass with
darker pockets. Here the glow is a soft blob field in five tones, hot in the middle of each lobe and deep at the seams; emission follows the tone, so
what glows is what looks bright.
"""
import numpy as np

from finish_lib import S, colour, despeckle, hexrgb, levels, mix, ramp, rng_for, to_u8
from finish_terrain import P

SPECS = {}


def lamp(name, dark, mid, hot, sx=2.2, veins=False):
    rng = rng_for(name)
    pal = np.array([hexrgb(dark), hexrgb(dark) * 0.5 + hexrgb(mid) * 0.5, hexrgb(mid), hexrgb(mid) * 0.5 + hexrgb(hot) * 0.5, hexrgb(hot)])
    u = mix(rng, [(0.3, 0, 0), (0.7, sx, sx)])
    k = despeckle(levels(u, (0.12, 0.2, 0.3, 0.25, 0.13)), 1, 0.5)
    img = colour(k, pal)
    emit = []
    for y in range(S):
        for x in range(S):
            t = int(k[y, x])
            if t >= 1:
                emit.append((x, y, img[y, x], (0, 90, 150, 215, 254)[t]))
    return to_u8(img), emit


def wax(name):
    rng = rng_for(name)
    pal = P("#e6dcc2", 0.05, (-2, -1, 0, 1))
    img = colour(levels(mix(rng, [(0.4, 0, 0), (0.6, 1.0, 5.0)]), (0.25, 0.5, 0.25)) + 1, pal)
    for x, ln in ((2, 6), (6, 9), (10, 5), (13, 8)):  # drips: a dark column ending in a round lit bead
        for y in range(ln):
            img[y, x] = pal[0] * 0.92
        img[ln, x] = pal[3]
    return to_u8(img)


def tiles(name, base, trim, marks, k=0.1):
    """Glazed tiles: four 8 px tiles, each bevelled (lit top-left, shaded bottom-right) and a different tone; one carries a mark."""
    rng = rng_for(name)
    pal = P(base, k, (-2, -1, 0, 1, 2))
    img = np.zeros((S, S, 3))
    tones = [2, 3, 1, 2]
    rng.shuffle(tones)
    for i, (cy, cx) in enumerate(((0, 0), (0, 8), (8, 0), (8, 8))):
        t = tones[i]
        img[cy:cy + 8, cx:cx + 8] = pal[t]
        img[cy, cx:cx + 8] = pal[min(t + 1, 4)]
        img[cy:cy + 8, cx] = pal[min(t + 1, 4)]
        img[cy + 7, cx:cx + 8] = pal[max(t - 1, 0)]
        img[cy:cy + 8, cx + 7] = pal[max(t - 1, 0)]
    tr = hexrgb(trim)
    for (x, y) in marks:
        img[y, x] = tr
    return to_u8(img)


def reg(name, fn):
    SPECS[name] = fn


reg("frost_lamp_shroom", lambda: lamp("frost_lamp_shroom", "#2a4e78", "#74a0c6", "#f2fbff"))
reg("thornglow_bulb", lambda: lamp("thornglow_bulb", "#5a0618", "#c0354a", "#ffc0b8", 1.8))
reg("lantern_fungus", lambda: lamp("lantern_fungus", "#1e4a44", "#4a9988", "#d8fff0"))
reg("hemomancy_candle", lambda: wax("hemomancy_candle"))
reg("frost_tiles", lambda: tiles("frost_tiles", "#6a86a2", "#eaf3fa", [(3, 3), (4, 4), (11, 12)]))
reg("sun_tiles", lambda: tiles("sun_tiles", "#c9b089", "#a86c1a", [(11, 3), (12, 4), (12, 3), (11, 4), (4, 11), (12, 12)], 0.07))
