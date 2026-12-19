"""Ingots, nuggets, raw ore and dust, round seven (19/12/2026): the composition of vanilla's iron, gold, copper and netherite ingots, the material ours.

The old silver, gehenite and vermilion ingots were boxy slabs seen from the side; moonsteel was a crescent; mirror_silver and veil_silver were small flat bars.
Vanilla's ingot is a bar lying on the diagonal: a hexagonal silhouette 16 wide, a lit top face with a bright edge on its upper left, a darker long side
below it that falls to the lower right, a dark outline of the material's own shade and two or three specular pixels.  The silhouette rows here are
measured from vanilla (left and right extent per row) and everything inside is drawn from our own ramps and marks; no pixel is copied.

    python tools/tex7_ingots.py [--out DIR] [names...]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex7_draw as D

ROOT = Path(__file__).resolve().parents[1]
ITEM = ROOT / "src/main/resources/assets/noctis/textures/item"

# (first, last) column per row of the bar
ROWS = {2: (10, 12), 3: (7, 13), 4: (4, 14), 5: (1, 14), 6: (0, 15), 7: (0, 15), 8: (0, 15), 9: (1, 15), 10: (1, 14), 11: (2, 12), 12: (3, 9), 13: (4, 7)}
NUG = {4: (6, 9), 5: (5, 10), 6: (4, 11), 7: (4, 11), 8: (4, 11), 9: (5, 10), 10: (6, 9)}


def top_edge(x):
    return 8.4 - 0.2 * x  # the line between the top face and the long side


def bar(ramp, spec, marks=None, vein=None, rim=None, side_ramp=None, seam=None, sheen=None, dissolve=False):
    """ramp: five tones dark to light.  spec: the specular colour.  marks: [(x, y, colour)] on top of everything.  rim: a pale light on the upper-left edge."""
    r = ramp
    sr = side_ramp or ramp
    shape = {(x, y) for y, (a, b) in ROWS.items() for x in range(a, b + 1)}
    edge = D.outline_of(shape)
    c = {}
    for (x, y) in shape:
        if (x, y) in edge:
            c[(x, y)] = D.shade(r[0], .8)
            continue
        if y < top_edge(x):  # top face: lightest at the left, a soft fall towards the right end
            k = 4 if x < 6 else 3
            if (x + y) % 5 == 0 and x > 5:
                k = 3 if x < 10 else 2
            c[(x, y)] = r[k] if y > 3 or x < 12 else r[3]
        else:  # long side: three bands falling to the lower right
            d = y - top_edge(x)
            c[(x, y)] = sr[2] if d < 1.9 else sr[1] if d < 3.4 else D.shade(sr[1], .78)
    # lit edge: the inner row of pixels along the upper-left of the top face
    for (x, y) in list(shape):
        if (x, y) in edge or y >= top_edge(x):
            continue
        if (x - 1, y) in edge or (x, y - 1) in edge:
            c[(x, y)] = (255, 255, 255) if rim is None else rim
    # the dark end of the bar (right) and the shade under the lit edge on the left end
    for (x, y) in shape:
        if (x, y) not in edge and x >= ROWS[y][1] - 1 and y >= top_edge(x) - .5:
            c[(x, y)] = D.shade(sr[1], .85)
    for (x, y, col) in [(4, 6, spec), (5, 5, spec), (9, 4, spec)]:
        if (x, y) in c and (x, y) not in edge:
            c[(x, y)] = col
    if sheen:  # a polished reflection stripe on the long side
        for (x, y) in sheen:
            if (x, y) in c and (x, y) not in edge:
                c[(x, y)] = spec
    if seam:
        for (x, y, col) in seam:
            if (x, y) in c:
                c[(x, y)] = col
    if vein:
        for (x, y, col) in vein:
            if (x, y) in c:
                c[(x, y)] = col
    for (x, y, col) in marks or []:
        if (x, y) in c:
            c[(x, y)] = col
    if dissolve:  # the veil: the far end thins out into mist
        for (x, y) in list(c):
            if x >= 13 and (x + y) % 2 == 0 and (x, y) in edge:
                del c[(x, y)]
    return c


def nugget(ramp, spec, marks=None):
    shape = {(x, y) for y, (a, b) in NUG.items() for x in range(a, b + 1)}
    edge = D.outline_of(shape)
    c = {}
    for (x, y) in shape:
        if (x, y) in edge:
            c[(x, y)] = D.shade(ramp[0], .8)
        else:
            d = (x - 4) * .6 + (y - 5)
            c[(x, y)] = ramp[4] if d < 1.3 else ramp[3] if d < 2.6 else ramp[2] if d < 3.8 else ramp[1]
    c[(6, 6)] = spec
    for (x, y, col) in marks or []:
        if (x, y) in c:
            c[(x, y)] = col
    return c


def raw(lobes, ramp, flecks, spec):
    """A raw ore cluster: a few overlapping lobes (cx, cy, rx, ry), each lit from the upper left, a dark outline and ore flecks (x, y, colour)."""
    own, who = {}, {}
    for li, (cx, cy, rx, ry) in enumerate(lobes):
        for y in range(16):
            for x in range(16):
                dx, dy = (x + .5 - cx) / rx, (y + .5 - cy) / ry
                d = dx * dx + dy * dy
                if d <= 1.0:
                    v = (dx + dy) * .5 + d * .6  # negative up and left (lit), positive down and right
                    prev = own.get((x, y))
                    if prev is None or v < prev:
                        own[(x, y)] = v
                        who[(x, y)] = li
    shape = set(own)
    edge = D.outline_of(shape)
    c = {}
    for (x, y), v in own.items():
        if (x, y) in edge:
            c[(x, y)] = D.shade(ramp[0], .8)
        else:
            c[(x, y)] = ramp[4] if v < -.45 else ramp[3] if v < -.1 else ramp[2] if v < .35 else ramp[1]
    for (x, y) in list(c):  # a crevice where one lobe meets the next
        if (x, y) not in edge and any(who.get((x + dx, y + dy), who[(x, y)]) != who[(x, y)] and own[(x, y)] > own.get((x + dx, y + dy), 9) for dx, dy in ((1, 0), (0, 1))):
            c[(x, y)] = D.shade(ramp[1], .7)
    for (x, y, col) in flecks:
        if (x, y) in c and (x, y) not in edge:
            c[(x, y)] = col
    for (x, y) in list(c):  # a lit edge pixel on the upper left of each lobe
        if (x, y) not in edge and ((x - 1, y) in edge or (x, y - 1) in edge) and c[(x, y)] == ramp[4]:
            c[(x, y)] = spec
    return c


def build():
    out = {}
    # silver: cold, polished.  Blue-white ramp, a long mirror stripe on the side, three white speculars.
    s = D.ramp("#d2dae6", 5, .36, 1.1)
    out["silver_ingot"] = bar(s, (255, 255, 255), sheen=[(3, 10), (4, 10), (5, 10), (6, 10)], rim=(240, 246, 255))
    # gehenite: obsidian-violet with a flesh-red vein crawling over the top face
    g = D.ramp("#6a4a92", 5, .36, 1.35)
    vein = [(6, 6, (176, 48, 64)), (7, 6, (176, 48, 64)), (8, 5, (176, 48, 64)), (9, 5, (214, 84, 92)), (5, 7, (120, 28, 48)), (10, 6, (120, 28, 48)), (11, 5, (176, 48, 64)), (3, 8, (120, 28, 48))]
    out["gehenite_ingot"] = bar(g, (222, 200, 255), vein=vein, rim=(196, 160, 240))
    # vermilion: red lacquer with a thin gold seam along the long side
    v = D.ramp("#c4402c", 5, .4, 1.4)
    seam = [(x, int(round(top_edge(x) + 1.6)), (236, 190, 70)) for x in range(3, 13)]
    out["vermilion_ingot"] = bar(v, (255, 214, 190), seam=seam, rim=(255, 150, 110))
    # moonsteel: a dark blue steel bar with a pale rim light and a small crescent cut into the side
    m = D.ramp("#5484c0", 5, .38, 1.3)
    cres = [(6, 10, (214, 236, 255)), (6, 11, (214, 236, 255)), (7, 11, (214, 236, 255)), (7, 9, (140, 190, 240))]
    out["moonsteel"] = bar(m, (236, 248, 255), marks=cres, rim=(222, 240, 255))
    # mirror silver: near-white with a cyan sky reflection and a bright diagonal gleam
    mi = D.ramp("#dfe6ee", 5, .5, 1.08)
    sky = [(x, int(round(top_edge(x) + 1)), (150, 210, 236)) for x in range(2, 12)] + [(x, int(round(top_edge(x) + 2)), (108, 168, 214)) for x in range(4, 11)]
    out["mirror_silver"] = bar(mi, (255, 255, 255), seam=sky, rim=(255, 255, 255))
    # veil silver: pale lavender silk-steel, the far end dissolving into mist
    vs = D.ramp("#a8a2d4", 5, .42, 1.25)
    out["veil_silver"] = bar(vs, (250, 246, 255), sheen=[(4, 10), (5, 10), (9, 9), (10, 9)], rim=(240, 234, 255), dissolve=True)
    # nuggets
    out["silver_nugget"] = nugget(D.ramp("#d2dae6", 5, .36, 1.1), (255, 255, 255))
    out["moonsteel_nugget"] = nugget(D.ramp("#5484c0", 5, .38, 1.3), (236, 248, 255), marks=[(8, 8, (214, 236, 255))])
    # raw ores: three lobes like vanilla's raw iron, each with its own arrangement and flecks of the metal
    out["raw_silver"] = raw([(5.2, 9.2, 4.6, 3.8), (10.4, 6.4, 4.4, 3.8), (10.6, 11, 3.6, 3.2)], D.ramp("#9aa4b6", 5, .4, 1.2), [(6, 8, (240, 244, 252)), (11, 6, (240, 244, 252)), (9, 11, (96, 104, 122)), (4, 10, (96, 104, 122))], (255, 255, 255))
    out["raw_gehenite"] = raw([(5, 8.6, 4.2, 4.2), (10.6, 8, 4.6, 4.4), (8, 12, 3.6, 2.4)], D.ramp("#5a3c80", 5, .36, 1.4), [(5, 7, (190, 52, 70)), (6, 9, (140, 30, 52)), (11, 7, (190, 52, 70)), (10, 10, (140, 30, 52)), (9, 6, (232, 100, 108))], (206, 176, 255))
    out["raw_moonsteel"] = raw([(4.6, 10.2, 3.8, 3.8), (8.4, 6.6, 3.8, 3.6), (11.8, 9, 3.4, 3.8), (8, 12.2, 4.4, 2.2)], D.ramp("#5486c4", 5, .38, 1.35), [(7, 5, (226, 244, 255)), (5, 9, (226, 244, 255)), (11, 8, (150, 200, 245)), (9, 11, (30, 52, 100))], (240, 250, 255))
    return {k: D.to_image(v) for k, v in out.items()}


if __name__ == "__main__":
    a = sys.argv[1:]
    outd = Path(a[a.index("--out") + 1]) if "--out" in a else ITEM
    outd.mkdir(parents=True, exist_ok=True)
    names = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] != "--out")]
    for n, im in build().items():
        if not names or n in names:
            Image.fromarray(im, "RGBA").save(outd / f"{n}.png")
    print("ingots written to", outd)
