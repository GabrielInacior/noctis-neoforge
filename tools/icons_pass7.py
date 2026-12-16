"""Item icons, pass 7 (epic 3, 17/12/2026). Runs after icons_pass6 in generate.py.

    python tools/icons_pass7.py [family ...] [--out DIR] [--list]

Families: vessels (every brew, vial, flask and oil at vanilla's bottle footprint), emblems (charms, amulets, banner items at a readable
size), eggs (spawn egg textures only, through tools/eggs_art.py). Deterministic.

Vanilla bottles: bounding box 9 x 13 (experience bottle 11 x 15), 78 to 113 opaque pixels when filled, a dark outline inside the box, a lit left
column, a shaded right column, a lighter liquid surface row, a white glint. Pass 6 brews were 12 to 14 wide, 16 tall and 130 to 190 px.
Each vessel here is a width profile (one number per row), a stopper, a liquid level, a liquid and a glass colour, so the silhouettes differ by
shape (tube, bulb, jug with handle, conical flask, decanter, lugged canteen, twin-bulb gourd, wine bottles, tins) and not by colour.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from icons_pass6 import hexrgb, shade  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ITEM = ROOT / "src/main/resources/assets/noctis/textures/item"
FAMILIES = {}


def nb4(c):
    x, y = c
    return ((x, y - 1), (x - 1, y), (x, y + 1), (x + 1, y))


def vessel(rows, cork, liquid, glass="#bcd6ee", level=1, opaque=False, marks=None, lugs=None, handle=None, sparks=None, band=None):
    """rows: total width of each glass row from the top. cork: (width, height, colour). level: first liquid row. marks: (rows of text, palette)
    drawn over the liquid, centred. lugs: row indices that get a one pixel ear on both sides. handle: (first row, last row) loop on the right."""
    cw, ch, ccol = cork
    widths = [cw] * ch + list(rows)
    par = max(widths) % 2
    widths = [w if w % 2 == par else w + 1 for w in widths]
    H = len(widths)
    y0 = (16 - H) // 2 + (0 if H % 2 else 0)
    mask, kind = {}, {}
    for i, w in enumerate(widths):
        x0 = (16 - w) // 2
        for x in range(x0, x0 + w):
            mask[(x, y0 + i)] = i
            kind[(x, y0 + i)] = "cork" if i < ch else "glass"
    if lugs:
        for r in lugs:
            i = ch + r
            w = widths[i]
            x0 = (16 - w) // 2
            for x in (x0 - 1, x0 + w):
                mask[(x, y0 + i)] = i
                kind[(x, y0 + i)] = "lug"
    if handle:
        a, b = handle
        xmax = max(x for (x, y), k in kind.items() if k == "glass")
        for i in range(ch + a, ch + b + 1):
            mask[(xmax + 2, y0 + i)] = i
            kind[(xmax + 2, y0 + i)] = "lug"
            if i in (ch + a, ch + b):
                mask[(xmax + 1, y0 + i)] = i
                kind[(xmax + 1, y0 + i)] = "lug"
    out = np.zeros((16, 16, 4), np.uint8)
    cells = set(mask)
    edge = {c for c in cells if any(n not in cells for n in nb4(c))}
    gl = hexrgb(glass)
    liq = hexrgb(liquid)
    lq0 = y0 + ch + level
    for (x, y) in cells:
        k = kind[(x, y)]
        i = mask[(x, y)]
        row_cells = [cx for (cx, cy) in cells if cy == y and kind[(cx, cy)] != "lug"]
        xl, xr_ = (min(row_cells), max(row_cells)) if row_cells else (x, x)
        if k == "cork":
            base = ccol
            col = shade(base, 1.25 if x == xl + 1 else (0.7 if x == xr_ - 1 else 1.0))
            if (x, y) in edge:
                col = shade(base, 0.32)
        elif k == "lug":
            col = shade(ccol if ccol else glass, 0.8) if (x, y) not in edge else shade(ccol, 0.32)
        else:
            if (x, y) in edge:
                col = shade(glass if not opaque else liquid, 0.34)
            elif y >= lq0 or opaque:
                src = liquid
                f = 1.0
                if x == xl + 1:
                    f = 1.32
                elif x == xr_ - 1:
                    f = 0.74
                if y == lq0 and not opaque:
                    f = max(f, 1.0) * 1.2
                if all((cx, y + 1) not in cells or (cx, y + 1) in edge for cx in (x,)) and (x, y + 1) in edge and f > 0.8:
                    f = min(f, 0.8)
                col = shade(src, f)
            else:
                f = 1.35 if x == xl + 1 else (0.78 if x == xr_ - 1 else 1.0)
                col = shade(glass, f * 0.95)
        out[y, x] = (*col, 255)
    # glint: one white pixel on the lit glass column, a row or two under the neck
    gy = y0 + ch + max(level, 2) if len(rows) > 5 else y0 + ch + 1
    for yy in range(gy, y0 + H - 2):
        row = [cx for (cx, cy) in cells if cy == yy and kind[(cx, cy)] == "glass"]
        if row and (min(row) + 1, yy) not in edge and rows[yy - y0 - ch] >= 5:
            out[yy, min(row) + 1] = (255, 255, 255, 255)
            break
    if marks:
        txt, pal = marks
        mh, mw = len(txt), max(len(r) for r in txt)
        liq_rows = [yy for yy in range(lq0, y0 + H - 1)]
        my = lq0 + max(1, (len(liq_rows) - mh) // 2 + 1) if not opaque else y0 + ch + max(1, (len(rows) - mh) // 2)
        cxm = 8 - mw // 2
        for r, line in enumerate(txt):
            for c, chh in enumerate(line):
                if chh != "." and chh in pal:
                    x, y = cxm + c, my + r
                    if (x, y) in cells and (x, y) not in edge:
                        out[y, x] = (*hexrgb(pal[chh]).astype(int), 255)
    if band:  # a paper or gold label band across the body: (row index of the glass rows, colour)
        bi, bc = band
        yy = y0 + ch + bi
        for x in range(16):
            if (x, yy) in cells and (x, yy) not in edge and kind[(x, yy)] == "glass":
                out[yy, x] = (*shade(bc, 1.0), 255)
    if sparks:
        for dx, dy, c in sparks:
            x, y = 8 + dx, y0 + dy
            if 0 <= x < 16 and 0 <= y < 16 and out[y, x, 3] == 0:
                out[y, x] = (*hexrgb(c).astype(int), 255)
    return out


def horn(body, tip, rim):
    """A drinking horn lying diagonally, mouth at the upper right (asymmetric, drawn by hand)."""
    rows = [
        "..........xxxx..",
        ".........xrllrx.",
        "........xblLllx.",
        ".......xbblLllx.",
        "......xbbbllllx.",
        ".....xbbbbllbx..",
        "....xbbbbbbbx...",
        "...xtbbbbbbx....",
        "..xttbbbbbx.....",
        ".xttbbbbx.......",
        ".xttbbx.........",
        "..xxxx..........",
    ]
    pal = {"x": shade(body, 0.3), "b": shade(body, 0.8), "l": shade(body, 1.05), "L": shade(body, 1.4), "t": shade(tip, 0.8), "r": shade(rim, 1.0)}
    out = np.zeros((16, 16, 4), np.uint8)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch in pal:
                out[y + 2, x] = (*pal[ch], 255)
    return out


EYE = (["x.x"], {"x": "#1c1018"})
CROSS = (["..w..", "..w..", "wwwww", "..w..", "..w.."], {"w": "#f8f4ec"})
CROSS3 = ([".w.", "www", ".w."], {"w": "#f8f4ec"})
MOON = (["wwww", "w...", "w...", "wwww"], {"w": "#fff4c8"})
SKULL = (["www", "xwx", ".w."], {"w": "#ecf0e0", "x": "#1c2a10"})
BOLT = (["..w.", ".w..", "..w."], {"w": "#f4faff"})
EYES2 = (["x...x"], {"x": "#1c1018"})
SPRIG = (["..g", ".g.", "g.g"], {"g": "#6aa84a"})
CROWN = (["g.g.g", "ggggg"], {"g": "#f0c84a"})

VESSELS = {
    # name: kwargs of vessel()
    "antivenom_vial": dict(rows=[5] * 11 + [3], cork=(3, 1, "#9a6a38"), liquid="#58c878", level=2),
    "rosewater_vial": dict(rows=[3, 3, 3, 3, 5, 7, 9, 9, 9, 9, 7, 5], cork=(3, 1, "#c84a6a"), liquid="#ff8aa8", level=6),
    "garlic_flask": dict(rows=[5, 5, 5, 7, 9, 9, 9, 9, 9, 9, 7], cork=(3, 1, "#e8e0c0"), liquid="#e8e0b8", glass="#c8d4cc", level=4, handle=(4, 8)),
    "wolfsbane_flask": dict(rows=[3, 3, 3, 5, 5, 7, 7, 9, 9, 9], cork=(3, 1, "#8a5a30"), liquid="#6a8aff", level=4),
    "royal_vintage": dict(rows=[3, 3, 3, 3, 5, 7, 9, 9, 9, 9], cork=(3, 2, "#e0b84a"), liquid="#c0182f", level=5, sparks=[(-6, 3, "#f8e08a"), (5, 2, "#f8e08a"), (-5, 9, "#f8e08a")]),
    "elder_draught": dict(rows=[3, 3, 5, 7, 9, 9, 9, 9, 7, 5], cork=(3, 1, "#a0a8b8"), liquid="#88d0ee", level=3, sparks=[(-6, 3, "#e8f8ff"), (5, 5, "#e8f8ff")]),
    "garlic_decoction": dict(rows=[7, 9, 9, 9, 9, 9, 9, 9, 7], cork=(9, 1, "#9a6a38"), liquid="#f2e8c4", level=1, marks=SPRIG),
    "mender_decoction": dict(rows=[5, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7], cork=(3, 1, "#8a5a30"), liquid="#e8506a", level=1, marks=CROSS3),
    "moon_draught": dict(rows=[3, 3, 5, 9, 9, 9, 9, 9, 9, 7, 5], cork=(3, 1, "#8a6a3a"), glass="#c8d0e0", liquid="#9ab4f0", level=2, lugs=[2], marks=MOON),
    "owlsight_decoction": dict(rows=[3, 5, 5, 3, 5, 7, 9, 9, 9, 9, 7], cork=(3, 1, "#8a5a30"), liquid="#f4c84a", level=1, marks=EYES2),
    "stormheart_decoction": dict(rows=[4] * 12, cork=(4, 1, "#8a6a3a"), liquid="#4aa8ff", level=1, marks=BOLT),
    "vampire_oil": dict(rows=[2, 2, 2, 2, 4, 6, 6, 6, 6, 6, 6, 6], cork=(2, 1, "#7a1a24"), liquid="#a01828", glass="#9aa8b0", level=5, band=(9, "#e8dcc0")),
    "beast_oil": dict(rows=[3, 5, 7, 9, 9, 9, 9, 7, 5], cork=(3, 1, "#d8c08a"), liquid="#8a5a30", glass="#8a5a30", opaque=True, marks=(["x.x", ".x.", "x.x"], {"x": "#4a2c14"})),
    "void_oil": dict(rows=[3, 5, 7, 7, 7, 7, 7, 7, 7, 5, 3], cork=(3, 1, "#2a2a3a"), liquid="#9a40ff", glass="#4a3a6a", level=0, marks=(["..w..", ".www.", "..w.."], {"w": "#e8d0ff"}), opaque=True),
    "necrophage_oil": dict(rows=[9] * 10, cork=(5, 1, "#4a3a2a"), liquid="#78c040", glass="#a8c8a0", level=1, marks=SKULL),
    "vintage_eclipse": dict(rows=[3, 3, 5, 7, 9, 9, 9, 9, 7], cork=(3, 1, "#6a2a2a"), liquid="#a82040", level=3, marks=(["w.w", ".x."], {"w": "#f4e8c0", "x": "#1c1018"})),
    "vintage_mist": dict(rows=[3, 3, 3, 5, 5, 5, 5, 5, 5, 5, 5, 5], cork=(3, 1, "#b0b0b8"), liquid="#b8b0d8", glass="#a8a8b8", level=3),
    "vintage_noble": dict(rows=[2, 2, 2, 4, 6, 6, 6, 6, 6, 6, 6, 6], cork=(2, 1, "#d8b04a"), liquid="#c02828", glass="#a8b0a8", level=4, band=(8, "#d8b04a")),
    "vintage_sire": dict(rows=[4, 4, 6, 8, 10, 10, 10, 10, 10, 8], cork=(4, 1, "#d8b04a"), liquid="#8a1020", level=3, marks=CROWN),
    "barkskin_salve": dict(rows=[9, 9, 9, 9, 7], cork=(11, 2, "#8a6a3a"), liquid="#7a5a38", glass="#6a5a44", level=0, opaque=True, marks=(["x.x.x"], {"x": "#4a3420"})),
    "wildheart_salve": dict(rows=[7, 9, 9, 9, 9, 7, 5], cork=(5, 1, "#4a8a3a"), liquid="#88c050", glass="#9a7a58", level=0, opaque=True, sparks=[(1, 3, "#6aa84a"), (2, 2, "#8ac85a")]),
}


def fam_vessels(out):
    for name, kw in VESSELS.items():
        Image.fromarray(vessel(**kw)).save(out / f"{name}.png")
    Image.fromarray(horn("#a8743c", "#3a2414", "#e8d4a0")).save(out / "beast_draught.png")
    return len(VESSELS) + 1


FAMILIES["vessels"] = fam_vessels


# ------------------------------------------------------------------------------------------------------------------ emblems, rings, charms
# Six signets and bands were the same ring with a gem on top, three sun badges were the same starburst, two sigils the same square plaque,
# and the grave, garlic and cinder charms the same teardrop. Now every piece is a set of parts (a band, a bezel, a plate, a loop) with its own
# silhouette; each part is shaded the vanilla way (dark outline, lit upper left, shade lower right) and the emblem is 6 to 8 px, a light
# colour on a dark plate or a dark one on a light plate.
from icons_pass6 import poly_fn  # noqa: E402


def disc(cx, cy, r):
    return {(x, y) for y in range(16) for x in range(16) if (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r * r}


def ring_cells(cx, cy, ro, ri):
    return {(x, y) for y in range(16) for x in range(16) if ri * ri < (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= ro * ro}


def box(x0, x1, y0, y1):
    return {(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)}


def pcells(pts):
    f = poly_fn(pts)
    return {(x, y) for y in range(16) for x in range(16) if f(x + 0.5, y + 0.5)}


def rows_cells(rows, ox=0, oy=0):
    return {(x + ox, y + oy) for y, r in enumerate(rows) for x, ch in enumerate(r) if ch not in ". "}


def paint(parts, emblem=(), sparks=(), outline=None):
    """parts: [(cells, colour)], painted in order (later parts cover earlier ones). emblem: [(cells, colour)] drawn on top, never over the outline."""
    out = np.zeros((16, 16, 4), np.uint8)
    owner = {}
    for cells, col in parts:
        for c in cells:
            owner[c] = col
    union = set(owner)
    # per part shading, by the part's own boundary
    shaded = {}
    for cells, col in parts:
        cs = set(cells)
        for (x, y) in cs:
            if (x, y) not in owner or owner[(x, y)] != col:
                continue
            up, lf = (x, y - 1) not in cs, (x - 1, y) not in cs
            dn, rt = (x, y + 1) not in cs, (x + 1, y) not in cs
            if (dn or rt) and not (up or lf):
                f = 0.72
            elif up or lf:
                f = 1.3 if not (dn or rt) else 1.0
            else:
                d = (x - min(a for a, _ in cs)) + (y - min(b for _, b in cs))
                span = (max(a for a, _ in cs) - min(a for a, _ in cs)) + (max(b for _, b in cs) - min(b for _, b in cs))
                f = 1.14 if d < span * 0.35 else (1.0 if d < span * 0.7 else 0.88)
            shaded[(x, y)] = shade(col, f)
    edge = {c for c in union if any(n not in union for n in nb4(c))}
    ocol = outline or shade(owner[next(iter(union))], 0.25)
    for c in union:
        out[c[1], c[0]] = (*(shade(owner[c], 0.28) if c in edge else shaded[c]), 255)
    for cells, col in emblem:
        for (x, y) in cells:
            if (x, y) in union and (x, y) not in edge:
                out[y, x] = (*hexrgb(col).astype(int), 255) if isinstance(col, str) else (*col, 255)
    for (x, y, col) in sparks:
        if 0 <= x < 16 and 0 <= y < 16 and out[y, x, 3] == 0:
            out[y, x] = (*hexrgb(col).astype(int), 255)
    return out


def ring(band, bezel_cells, bezel_col, band_col, emblem=(), ro=5.2, ri=2.3, cy=9.9, extra=()):
    parts = [(ring_cells(8, cy, ro, ri), band_col), (bezel_cells, bezel_col)] + list(extra)
    return paint(parts, emblem)


def crown_cells():
    return box(5, 10, 3, 6) | {(5, 1), (5, 2), (7, 1), (7, 2), (8, 2), (10, 1), (10, 2)} | {(6, 2), (9, 2)}


def ears_head():
    return box(5, 10, 3, 6) | {(5, 1), (5, 2), (6, 2), (9, 2), (10, 2), (10, 1)} | {(7, 7), (8, 7)}


def star4(cx, cy, r):
    return {(x, y) for y in range(16) for x in range(16)
            if abs(x + 0.5 - cx) ** 0.9 + abs(y + 0.5 - cy) ** 0.9 <= r ** 0.9}


GOLD, SILV, IRON = "#d8a838", "#b8c0d0", "#5a5e6a"
BAT_ROWS = [
    "..............",
    ".....#..#.....",
    "....##..##....",
    "...########...",
    "..##########..",
    ".############.",
    "##############",
    "##############",
    "##############",
    ".############.",
    ".##.####.##.#.",
    ".#...####...#.",
    "......##......",
]
CLOUD_ROWS = [
    "..............",
    "...##...##....",
    "..####.####...",
    ".############.",
    "##############",
    "##############",
    "##############",
    ".############.",
    "..##.####.##..",
    "...#..##..#...",
]
BAT_EMB = ["..###.", ".##...", "##....", "##....", ".##...", "..###."]
MIST_EMB = ["..###.", ".#..##", "#.##.#", "#.#..#", ".#.##.", "..##.."]


def starpoly(cx, cy, spec, n):
    """A star polygon: spec(k) -> radius for vertex k of n, starting at the top and going clockwise."""
    import math
    pts = []
    for k in range(n):
        a = -math.pi / 2 + 2 * math.pi * k / n
        r = spec(k)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pcells(pts)


def sunrise():
    import math
    pts = [(2.0, 11.9)]
    for k in range(13):
        a = math.pi + math.pi * k / 12
        r = 8.2 if k % 2 == 1 else 4.6
        pts.append((8 + r * math.cos(a), 11.9 + r * math.sin(a)))
    pts.append((14.0, 11.9))
    return pcells(pts)


def star8(cx, cy):
    return starpoly(cx, cy, lambda k: 6.4 if k % 2 == 0 else 2.7, 16)


def zealot():
    return starpoly(8, 8, lambda k: (7.9 if k % 4 == 0 else (5.0 if k % 4 == 2 else 2.6)), 16)


def emblems():
    I = {}
    I["garnet_signet"] = ring(None, disc(8, 4.2, 3.4), "#c01838", GOLD, emblem=[({(7, 3), (6, 3)}, "#ffb0c0")])
    I["kings_signet"] = ring(None, crown_cells(), "#e8b83c", GOLD, emblem=[({(6, 4), (7, 4), (8, 4), (9, 4)}, "#c8203c"), ({(7, 5), (8, 5)}, "#3a6ae0")])
    I["sanguine_signet"] = ring(None, pcells([(8, 0.6), (11.6, 5.0), (8, 8.6), (4.4, 5.0)]), "#c01430", IRON, emblem=[({(7, 3), (7, 4)}, "#ffb0b8")])
    I["iolite_ring"] = ring(None, pcells([(5.2, 4), (6.8, 1.0), (9.2, 1.0), (10.8, 4), (9.2, 7.0), (6.8, 7.0)]), "#7a58d8", SILV,
                            emblem=[({(7, 2), (6, 3)}, "#e8e0ff")], extra=[({(4, 3), (4, 4), (11, 3), (11, 4)}, "#d0d8e8")])
    I["silver_seal_ring"] = ring(None, box(5, 10, 1, 6), "#d8dce8", SILV,
                                 emblem=[({(6, 2), (7, 2), (8, 2), (6, 3), (7, 4), (8, 4), (9, 4), (9, 5), (8, 5), (6, 5)}, "#4a4e60")])
    I["howlers_band"] = ring(None, ears_head(), "#9aa0b0", "#8a6a48",
                             emblem=[({(6, 4), (9, 4)}, "#f4d04a"), ({(7, 6), (8, 6)}, "#2a2a34")])
    I["veil_silver_ring"] = ring(None, star4(8, 4.4, 4.4), "#e8e0ff", SILV, ri=3.3, ro=5.0, emblem=[({(7, 3), (7, 4)}, "#ffffff")],
                                 extra=[({(3, 7), (12, 7)}, "#f4f0ff")])
    I["vermilion_band"] = paint([(ring_cells(8, 8.4, 6.0, 2.8), "#e8602a")], emblem=[(ring_cells(8, 8.4, 4.8, 4.0) | ring_cells(8, 8.4, 3.6, 3.2), "#8a2a10")])
    I["cinder_opal_band"] = ring(None, {(x, y) for y in range(16) for x in range(16) if ((x + 0.5 - 8) / 3.6) ** 2 + ((y + 0.5 - 4.2) / 2.7) ** 2 <= 1}, "#f08a3a", IRON,
                                 emblem=[({(7, 4), (8, 4)}, "#fff0a0"), ({(9, 3)}, "#c8401a")])
    I["dawn_sigil"] = paint([(sunrise(), "#f4b830"), (box(1, 14, 12, 14), "#d8781c")], emblem=[(disc(8, 10, 2.0), "#fff4c0")])
    needle = {(2, 14), (3, 14), (3, 13), (4, 13), (4, 12), (5, 12), (5, 11), (6, 11), (6, 10), (7, 10), (7, 9)}
    I["sunburst_pin"] = paint([(needle, "#a8aebc"), (star8(10.5, 5.5), "#f4c030")], emblem=[(disc(10.5, 5.5, 1.5), "#fff4b0")])
    I["zealot_sigil"] = paint([(zealot(), "#c8a040")], emblem=[(disc(8, 8, 1.9), "#c82020")])
    I["sigil_bats"] = paint([(rows_cells(BAT_ROWS, 1, 1), "#3e2c5c")], emblem=[(rows_cells(BAT_EMB, 6, 4), "#e8c860")])
    I["sigil_mist"] = paint([(disc(5.3, 8.8, 3.3) | disc(9, 6.6, 3.9) | disc(11.8, 9.4, 3.0) | box(3, 13, 9, 11) | {(4, 12), (5, 12), (8, 12), (9, 12), (12, 12)}, "#6f82a8")], emblem=[(rows_cells(MIST_EMB, 5, 4), "#f4f8ff")])
    # charms: a loop of cord on a distinct body
    loop = {(7, 1), (8, 1), (6, 2), (9, 2), (6, 3), (9, 3)}
    tomb = box(4, 11, 6, 13) | {(x, y) for (x, y) in disc(7.99, 6.5, 4.0) if y <= 6}
    I["grave_charm"] = paint([(loop, "#8a6a3a"), (tomb, "#8a96a0")],
                             emblem=[({(7, 7), (8, 7), (7, 8), (8, 8), (5, 9), (6, 9), (7, 9), (8, 9), (9, 9), (10, 9), (7, 10), (8, 10), (7, 11), (8, 11)}, "#2c3640")])
    bulb = disc(8, 9.3, 4.8) | {(7, 4), (8, 4), (7, 5), (8, 5), (6, 5), (9, 5), (7, 6), (8, 6)}
    I["garlic_charm"] = paint([({(7, 1), (8, 1), (7, 2), (9, 2), (8, 3)}, "#7aa84a"), (bulb, "#ece4d2"), ({(6, 14), (8, 14), (10, 14), (7, 13), (9, 13)}, "#a89878")],
                              emblem=[({(8, 6), (8, 7), (8, 8), (8, 9), (8, 10), (5, 8), (5, 9), (5, 10), (11, 8), (11, 9), (11, 10), (6, 12), (10, 12)}, "#b8a88a")])
    hexa = pcells([(5.2, 2.5), (10.8, 2.5), (14, 8.5), (10.8, 14.5), (5.2, 14.5), (2, 8.5)])
    I["cinder_charm"] = paint([({(7, 0), (8, 0), (6, 1), (9, 1)}, "#8a8fa0"), (hexa, "#5a5e6a")],
                              emblem=[(box(6, 9, 6, 11), "#f06a1a"), ({(7, 7), (8, 7), (7, 8), (8, 8)}, "#ffd060"), ({(7, 5), (11, 7)}, "#f06a1a")])
    return I


def fam_emblems(out):
    items = emblems()
    for k, a in items.items():
        Image.fromarray(a).save(out / f"{k}.png")
    return len(items)


FAMILIES["emblems"] = fam_emblems


def main(argv):
    if "--list" in argv:
        print("\n".join(FAMILIES))
        return
    out = Path(argv[argv.index("--out") + 1]) if "--out" in argv else ITEM
    out.mkdir(parents=True, exist_ok=True)
    names = [a for a in argv if a in FAMILIES] or list(FAMILIES)
    total = sum(FAMILIES[n](out) for n in names)
    print(f"icons_pass7: {total} icons written ({', '.join(names)})")


if __name__ == "__main__":
    main(sys.argv[1:])
