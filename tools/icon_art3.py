"""Item icons, round three (19/12/2026): the grimoire and two of the starting relics, drawn by hand as 16x16 grids.

The old grimorio was a purple cushion (no book silhouette), the medalha an orange beetle with antennae (a ribbon read as feelers), the presa a
feather.  Here:

    grimorio   a closed tome seen from the front: dark spine with two gold bands, purple cover lit from the top left, a gold crescent and
               a dot (the sigil), gold corner caps, page edges on the right and bottom (vanilla's book shows its pages the same way)
    medalha    a round gold medal on a red ribbon folded into a V, a raised cross on the face, a dark rim on the lower right
    presa      an upright fang: a warm root, enamel lit on the left and shaded on the right, a curved taper to a sharp tip

Legend per icon below.  Run `python tools/icon_art3.py` after tools/assets.py and tools/sprites.py (they write the older versions); it
writes textures/item only.  `--sheet OUT.png` renders a review sheet next to the vanilla book, totem, bone and rabbit foot.
"""
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ITEM = ROOT / "src/main/resources/assets/noctis/textures/item"

ICONS = {}

ICONS["grimorio"] = ({
    "O": "1a0e28", "s": "2a1546", "S": "40226a", "m": "5a3490", "h": "8a5cc8", "l": "7648b0", "d": "3a2062",
    "g": "e8b13a", "G": "ffe27c", "y": "a8761e", "p": "f2e9d0", "q": "c4b794",
}, [
    "................",
    "..OOOOOOOOOOOO..",
    "..OsShhmmmmgpO..",
    "..OgGmlmmmmmqO..",
    "..OsSmlmmmmmpO..",
    "..OsSmmGGmmmqO..",
    "..OsSmGymmmmpO..",
    "..OsSmGymmGmqO..",
    "..OsSmGymmmmpO..",
    "..OsSmmGGmmmqO..",
    "..OsSmmmmmmmpO..",
    "..OsSmdmmmmdqO..",
    "..OgGmddddgdpO..",
    "..OqpppqpppqpO..",
    "..OOOOOOOOOOOO..",
    "................",
])

ICONS["presa"] = ({
    "O": "3b2a1a", "p": "fff7de", "q": "e6d8ae", "r": "bba97a", "s": "c89a58", "t": "9a6e38", "b": "b8243a",
}, [
    "................",
    "...OOOOOOO......",
    "..OssstttrO.....",
    "..OsssttrrO.....",
    "...OpqqqrO......",
    "...OpqqqrO......",
    "....OpqqqrO.....",
    "....OpqqqrO.....",
    ".....OpqqqrO....",
    "......OpqqrO....",
    ".......OpqqrO...",
    "........OpqrO...",
    ".........OqrO...",
    "..........OqO...",
    "...........OO...",
    "................",
])


def medal():
    pal = {"O": "4a2c0a", "g": "e8a830", "G": "ffe27c", "y": "a8701a", "w": "7a4a10", "R": "c42c44", "r": "7a1428", "x": "fff3b0"}
    g = [["."] * 16 for _ in range(16)]
    ribbon = [(3, 4, 11, 12), (4, 5, 10, 11), (5, 6, 9, 10), (6, 7, 8, 9)]  # left a, b ; right a, b per row
    for y, (a, b, c, d) in enumerate(ribbon):
        g[y][a], g[y][b] = "r", "R"
        g[y][c], g[y][d] = "R", "r"
    g[3][6], g[3][7], g[3][8], g[3][9] = "r", "R", "R", "r"
    g[4][7], g[4][8] = "O", "O"
    cx, cy, rad = 7.5, 9.6, 5.0
    for y in range(16):
        for x in range(16):
            d = ((x - cx) ** 2 + (y - cy) ** 2) ** .5
            if d <= rad + .35 and y >= 5:
                ring = d > rad - 1.0
                if d > rad - .3:
                    c = "O"
                elif ring:
                    c = "w" if (x + y) > (cx + cy) else "G"
                else:
                    c = "g" if (x + y) <= (cx + cy) + 1 else "y"
                g[y][x] = c
    cross = [(7, 7), (8, 7), (7, 8), (8, 8), (5, 9), (6, 9), (7, 9), (8, 9), (9, 9), (10, 9), (7, 10), (8, 10), (7, 11), (8, 11), (7, 12), (8, 12)]
    for x, y in cross:
        g[y][x] = "x" if (x, y) in ((7, 7), (5, 9), (7, 9)) else "G"
    for x, y in ((8, 9), (9, 9), (10, 9), (8, 10), (8, 11), (8, 12), (8, 8)):
        g[y + 0][x] = "y" if (x, y) in ((10, 9), (8, 12), (8, 11)) else g[y][x]
    return pal, ["".join(r) for r in g]


ICONS["medalha"] = medal()
ICONS = {k: v for k, v in ICONS.items()}


def _poly(points, tones, outline, speck=(), edge=None):
    """Polygon icon: body tone by diagonal (light top left), a dark rim, optional specks and a lit edge colour on the top left rim."""
    from PIL import ImageDraw
    m = Image.new("L", (64, 64), 0)
    ImageDraw.Draw(m).polygon([(x * 4 + 2, y * 4 + 2) for x, y in points], fill=255)
    m = m.resize((16, 16), Image.BOX)
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    inside = {(x, y) for y in range(16) for x in range(16) if m.getpixel((x, y)) >= 128}
    xs = [x for x, _ in inside]
    ys = [y for _, y in inside]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    for (x, y) in inside:
        rim = any((x + dx, y + dy) not in inside for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        t = ((x - x0) / max(1, x1 - x0) + (y - y0) / max(1, y1 - y0)) / 2
        c = tones[min(len(tones) - 1, int(t * len(tones)))]
        if rim:
            lit = (x - 1, y) not in inside or (x, y - 1) not in inside
            c = edge if (edge and lit) else outline
        im.putpixel((x, y), tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) + (255,))
    for (x, y, c) in speck:
        if (x, y) in inside:
            im.putpixel((x, y), tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) + (255,))
    return im


def sunstone():
    """A four-pointed spark with a fat centre: the sun in miniature (the old icon was a round gold ball like cinder opal)."""
    import math
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    cx = cy = 7.5
    pts = {}
    for y in range(16):
        for x in range(16):
            dx, dy = x - cx, y - cy
            d = (dx * dx + dy * dy) ** .5
            a = math.atan2(dy, dx)
            r = 4.0 + 3.6 * max(0, math.cos(4 * a)) ** 2.2
            if d <= r:
                pts[(x, y)] = d
    ramp = ["a8701a", "e8a830", "ffd24a", "fff0a0", "ffffff"]
    for (x, y), d in pts.items():
        rim = any((x + ox, y + oy) not in pts for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        k = 3 - (x - cx) / 4.0 * .6 - (y - cy) / 4.0 * .6 - d / 5.0
        c = "5a3408" if rim else ramp[max(0, min(4, int(round(k))))]
        if d < 1.8:
            c = "ffffff" if not rim else c
        im.putpixel((x, y), tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) + (255,))
    return im


SHAFT = {6: 10, 7: 9, 8: 8, 9: 7, 10: 6, 11: 5, 12: 4, 13: 3}  # row: first column of the three pixel shaft (the diagonal every Noctis long weapon shares)


def _shaft(im, cols, wrap=None, wrap_rows=()):
    a, b, c = cols
    for y, x0 in SHAFT.items():
        for i, col in enumerate((a, b, c)):
            if wrap and y in wrap_rows:
                col = wrap[i]
            im.putpixel((x0 + i, y), tuple(int(col[k:k + 2], 16) for k in (0, 2, 4)) + (255,))
    for x, col in ((11, a), (12, b), (13, c)):
        im.putpixel((x, 5), tuple(int(col[k:k + 2], 16) for k in (0, 2, 4)) + (255,))
    for x in (3, 4):
        im.putpixel((x, 14), tuple(int(c_[k:k + 2], 16) for k in (0, 2, 4)) + (255,)) if (c_ := c) else None


def _scythe(shaft, blades, extra=(), wrap=None, wrap_rows=()):
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    _shaft(im, shaft, wrap, wrap_rows)
    for b in blades:
        im.alpha_composite(b)
    for (x, y, c) in extra:
        im.putpixel((x, y), tuple(int(c[k:k + 2], 16) for k in (0, 2, 4)) + (255,))
    return im


def reaper_scythe():
    """Pale reaper: one long thin crescent hanging to the left with a hooked tip, a bone-white shaft and a skull for the pommel."""
    blade = _poly([(13.5, 3), (9.5, 1), (5, 1), (1.5, 3.5), (0.5, 8), (1.8, 8.5), (2.6, 5.4), (6, 3.6), (9.5, 3.8), (13.5, 5)],
                  ["f4f4f6", "c8c8d0", "9a9aa6", "6a6a78"], "1a1a22", edge="ffffff")
    skull = [(3, 14, "e8e0c8"), (4, 14, "e8e0c8"), (2, 15, "b8ac8a"), (3, 15, "1a1410"), (4, 15, "1a1410"), (5, 15, "b8ac8a")]
    return _scythe(("e8e0c8", "b8ac8a", "6a5f48"), [blade], skull)


def sanguine_scythe():
    """Blood scythe: a toothed crescent with a counter-blade on the other side of the socket, a red cloth wrap and a dripping edge."""
    left = _poly([(13.5, 3), (9, 1), (5, 1.3), (2, 3.6), (1, 8), (2.4, 6.5), (3.2, 5.4), (4.2, 6.2), (5.2, 4.6), (6.4, 5.6), (7.6, 4.2), (9, 5.2), (11, 4.4), (13.5, 5)],
                 ["f0b8ac", "d8605c", "a83040", "6a1c26"], "260810", edge="ffd0c4")
    right = _poly([(13, 3), (14.5, 0.8), (15.8, 3), (15.2, 6.5), (13.8, 5)], ["d8605c", "a83040", "6a1c26"], "260810")
    drip = [(1, 9, "c62f48"), (1, 10, "8e1c30"), (7, 6, "c62f48")]
    return _scythe(("6d4b22", "4f3517", "2b1a0a"), [left, right], drip, ("c62f48", "8e1c30", "5a1020"), (8, 9, 12))


def gehenite_reaper():
    """Gehenite war scythe: a straight heavy blade pointing left, a back spike, a violet gem in the socket (no curve at all)."""
    blade = _poly([(13.5, 3.5), (6, 1.5), (0.5, 3), (4, 5.2), (13.5, 6)], ["8a72b8", "5a4a82", "3a2d5a", "1e1530"], "0b0813", edge="b8a0e0")
    spike = _poly([(12.5, 3.5), (15.5, 0.3), (15, 4.2), (13, 6)], ["6a5a92", "3a2d5a", "1e1530"], "0b0813", edge="b8a0e0")
    gem = [(12, 4, "e0b0ff"), (12, 5, "9a5ae0"), (11, 4, "b070f0")]
    return _scythe(("5a4a78", "3a2d55", "1e1530"), [blade, spike], gem)


SCYTHES = {"reaper_scythe": reaper_scythe, "sanguine_scythe": sanguine_scythe, "gehenite_reaper": gehenite_reaper}

GEM_ART = {
    "sunstone": sunstone,
    "bloodstone": lambda: _poly([(2.5, 9.5), (3, 4.5), (7, 1.5), (12.5, 2.5), (14.5, 8), (12.5, 13), (6, 14.5)],
                                ["4a8a58", "336a42", "264f33", "183626"], "0c1e14", [(6, 6, "e0485a"), (7, 6, "a01c30"), (7, 7, "a01c30"), (10, 9, "e0485a"), (11, 9, "a01c30"), (9, 4, "a01c30"), (5, 10, "a01c30"), (6, 10, "7a1224")], edge="9adca4"),
    "eclipse_shard": lambda: _poly([(8, .5), (12.5, 8), (10, 15), (5.5, 12.5), (3, 6)],
                                   ["5a3a88", "3a2260", "261644", "140a2a"], "0a0418", [(7, 5, "ffe8a0"), (8, 4, "ffd070"), (6, 8, "c8a8ff"), (9, 10, "7a58b8")], edge="ffd678"),
}


def render(name):
    if name in SCYTHES:
        return SCYTHES[name]()
    if name in GEM_ART:
        return GEM_ART[name]()
    pal, rows = ICONS[name]
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), name
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c != ".":
                v = pal[c]
                im.putpixel((x, y), (int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16), 255))
    return im


def write():
    names = list(ICONS) + list(GEM_ART) + list(SCYTHES)
    for n in names:
        render(n).save(ITEM / f"{n}.png")
    return len(names)


if __name__ == "__main__":
    print(f"icon_art3: {write()} icons written")
