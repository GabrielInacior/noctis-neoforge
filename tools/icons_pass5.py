"""Item icons, pass 5 (epic 3, 16/12/2026): hand-drawn pixel maps for the icons that were the weakest next to vanilla.

Each icon is an ASCII map (16 columns, 16 rows after placing) with a palette of ramps. Symmetric objects are drawn as a left half and
mirrored (`sym`), so nothing comes out lopsided. Material letters: `abcde` first ramp (dark to light, c is the base), `fghij` second,
`klmno` third, `pqrst` fourth; `w` white, `x` the outline (set per icon). An outline of `x` is added around every opaque cell, the way
vanilla outlines its items. Light comes from the top left, shade falls to the lower right; one highlight, one shadow per facet.

Footprints follow vanilla: books x 2..14 y 1..14, bottles x 4..12 y 2..14, gems 10 x 12, ingots the 15 x 11 bar, smithing templates
11 x 14, keys 6 to 8 wide and 16 tall. Nothing is a recolour: every family member has its own silhouette.

    python tools/icons_pass5.py [names ...] [--out DIR] [--list]

Deterministic and idempotent. Writes textures/item (or DIR). Socket overlays and models are not touched (none of these icons has one
except sigil_tome, which this pass leaves alone).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ITEM = ROOT / "src/main/resources/assets/noctis/textures/item"
ICONS = {}


def hexrgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def ramp5(h):
    """Five tones dark to light around base h: shade 0.52 and 0.76 (cooler), base, light 1.22 and 1.5 (warmer, towards white)."""
    b = hexrgb(h)
    out = []
    for f in (0.52, 0.76, 1.0, 1.22, 1.5):
        if f < 1:
            c = b * f + np.array([-2.0, 0.0, 6.0]) * (1 - f) * 2
        else:
            c = b * (1 + (f - 1) * 0.55) + (255 - b) * (f - 1) * 0.32 + np.array([5.0, 2.0, -5.0]) * (f - 1) * 2
        out.append(np.clip(c, 0, 255))
    return out


def palette(a=None, f=None, k=None, p=None, x=None, extra=None):
    pal = {}
    for letters, col in (("abcde", a), ("fghij", f), ("klmno", k), ("pqrst", p)):
        if col:
            for ch, c in zip(letters, ramp5(col)):
                pal[ch] = c
    pal["w"] = np.array([255, 255, 255.0])
    base = pal.get("c", np.array([60, 60, 70.0]))
    pal["x"] = hexrgb(x) if x else np.clip(base * 0.3, 0, 255)
    for k_, v in (extra or {}).items():
        pal[k_] = hexrgb(v)
    return pal


def sym(half, odd=False):
    """Mirror the left half (the centre column is included once when odd)."""
    out = []
    for r in half:
        r = r.rjust(8, ".")
        out.append(r + (r[-2::-1] if odd else r[::-1]))
    return out


def place(rows, ox=None, oy=0):
    w = max(len(r) for r in rows)
    ox = (16 - w) // 2 if ox is None else ox
    grid = [["."] * 16 for _ in range(16)]
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch != "." and 0 <= y + oy < 16 and 0 <= x + ox < 16:
                grid[y + oy][x + ox] = ch
    return grid


def outline(grid):
    g = [r[:] for r in grid]
    for y in range(16):
        for x in range(16):
            if grid[y][x] == ".":
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < 16 and 0 <= xx < 16 and grid[yy][xx] != ".":
                        g[y][x] = "x"
                        break
    return g


def render(grid, pal):
    a = np.zeros((16, 16, 4), np.uint8)
    for y in range(16):
        for x in range(16):
            ch = grid[y][x]
            if ch != ".":
                a[y, x] = (*[int(round(v)) for v in pal[ch]], 255)
    return a


def icon(name, pal, rows, ox=None, oy=0, half=False, odd=False, add_outline=True):
    def build():
        r = sym(rows, odd) if half else rows
        g = place(r, ox, oy)
        if add_outline:
            g = outline(g)
        return render(g, pal)
    ICONS[name] = build


def overlay(grid_rows, mapping):
    return grid_rows


# ------------------------------------------------------------------------------------------------------------------ vanilla footprints
BOOK_MASK = [
    "................", "........111.....", "......111221....", "....111222221...", "..111222122221..", "111222222122221.",
    "1122212222122211", "111222122222113.", "117122222211575.", "0187122211577511", ".018711157751100", "..018757751100..",
    "...018751100....", "....011100......", ".....000........", "................",
]
PAPER_MASK = [
    "................", "................", ".........66.....", "........6986....", "......6689996...", ".....699999985..",
    "...668999999965.", "..68999999999865", ".68999999999995.", "..589999999985..", "...5899999955...", "....5899975.....",
    ".....58755......", "......55........", "................", "................",
]


def cells(mask):
    return {(x, y) for y, r in enumerate(mask) for x, ch in enumerate(r) if ch != "."}


def edge_cells(cs):
    return {(x, y) for (x, y) in cs if any((x + dx, y + dy) not in cs for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))}


def vanilla_outline(grid, cs):
    for (x, y) in edge_cells(cs):
        grid[y][x] = "x"


# ------------------------------------------------------------------------------------------------------------------ books
# The vanilla closed book lies at an angle: front cover up (lit from the top left), a dark cover thickness on the lower left and a pale
# page edge on the lower right. The footprint is the vanilla alpha mask; each tome has its own emblem AND its own cover pattern.
def tome(name, cover, trim, emblem, pattern, pages="#f6efd8", spine=None, extra=None):
    pal = palette(a=cover, f=trim, k=pages, p=spine or cover, x=None)
    pal["x"] = np.clip(hexrgb(spine or cover) * 0.28, 0, 255)
    cs = cells(BOOK_MASK)
    g = [["."] * 16 for _ in range(16)]
    for (x, y) in cs:
        sl = (y - 9.5) - 0.75 * x          # > -k: near the lower-left edge
        sr = (y - 9.5) + 0.6 * (x - 15.5)  # > -k: near the lower-right edge
        su = (y - 5.5) + 0.5 * x           # small: near the upper-left edge
        near = max(sl, sr)
        if near > -2.6:                    # the page block along both lower edges, a pale V with a lit upper line
            ch = "n" if near < -1.3 else ("m" if near < -0.3 else "l")
        elif near > -3.6:                  # the cover thickness, one dark line above the pages
            ch = "b"
        else:
            ch = "c"
            if su < 1.6 or x + y < 8:
                ch = "d"
            if su < 0.2 and x + y < 7:
                ch = "e"
            if (x > 11 and y < 7) or near > -4.3:
                ch = "b" if near > -4.3 and x + y > 12 else ch
        g[y][x] = ch
    for (y, x, ch) in pattern:
        if (x, y) in cs and g[y][x] in "abcde":
            g[y][x] = ch
    # emblem 5 x 5, centred on the cover face at (8, 6)
    for r, row in enumerate(emblem):
        for c, ch in enumerate(row):
            if ch != ".":
                g[4 + r][6 + c] = ch
    if extra:
        extra(g, cs)
    vanilla_outline(g, cs)
    ICONS[name] = lambda g=g, pal=pal: render(g, pal)


def pat(rows):
    """Turn ASCII rows (16 wide, from y 0) into (y, x, ch) overrides."""
    return [(y, x, ch) for y, r in enumerate(rows) for x, ch in enumerate(r) if ch != "."]


BAT5 = ["j...j", "jj.jj", "jjijj", ".jij.", "..j.."]
SUN5 = ["..j..", ".jij.", "jjwjj", ".jij.", "..j.."]
FLAKE5 = ["j.j.j", ".jwj.", "jwwwj", ".jwj.", "j.j.j"]
BATW5 = ["j.j.j", "jjjjj", ".jwj.", "..j..", "....."]


def studs(g, cs):  # a gold frame line along the cover edge and four corner studs, a clasp chain on the page edge
    for (x, y) in ((4, 4), (11, 3), (3, 8), (11, 9)):
        if g[y][x] != "x":
            g[y][x] = "i"
    for (x, y) in ((12, 7), (13, 8)):
        g[y][x] = "j"


def ribbon_mark(g, cs):  # a ribbon bookmark hanging over the page edge
    for (x, y) in ((9, 11), (9, 12), (10, 11), (10, 12), (9, 13)):
        if (x, y) in cs:
            g[y][x] = "c" if y < 12 else "b"


def rimed(g, cs):  # frost fringe on the top edges
    for (x, y) in ((6, 2), (7, 2), (4, 3), (5, 3), (9, 3), (10, 3), (13, 5)):
        if (x, y) in cs:
            g[y][x] = "j"


def band(g, cs):  # a black spine band with a stitched strap
    for (x, y) in ((2, 6), (3, 7), (4, 8), (5, 9), (6, 10)):
        g[y][x] = "p"
        g[y][x + 1] = "q" if y % 2 else "p"


tome("grimorio", "#4a2a6a", "#d8b04a", BAT5, pat([
    "................", "................", "................", ".....ii.........", "................", "................",
    "................", "................", "................", "................"]), extra=studs)
tome("codex_dawn", "#b8801c", "#fff0b0", SUN5, pat([
    "................", "................", ".......j........", "......j.j.......", "................", "................",
    "................", "..i.............", "................", "................"]), extra=ribbon_mark, spine="#8a5a10")
tome("codex_frost", "#8fb4d4", "#f4fbff", FLAKE5, pat([
    "................", "................", "................", "..j.....j.......", "................", "................",
    "................", "....j...j.......", "................", "................"]), extra=rimed, spine="#5c7e9c", pages="#eef6fb")
tome("codex_vesper", "#7a1830", "#d8a04a", BATW5, pat([
    "................", "................", "................", "...i.i.i........", "................", "................",
    "................", "......i.i.i.....", "................", "................"]), extra=band, spine="#4a0c1c")


# ------------------------------------------------------------------------------------------------------------------ oaths
# The oaths are crafted from paper and used to swear a bloodline (Bloodline.java, Codex.java: "craft the Oath of one bloodline and use it").
# So each is a sealed paper scroll on the vanilla paper footprint, tied with a ribbon; the 13 differ by wax seal shape, ribbon colour and
# the one emblem pressed into the wax.
SEAL_TRIM = {"round": [(0, 0), (4, 0), (0, 4), (4, 4)], "square": [],
             "diamond": [(0, 0), (1, 0), (0, 1), (4, 0), (3, 0), (4, 1), (0, 4), (1, 4), (0, 3), (4, 4), (3, 4), (4, 3)],
             "shield": [(0, 3), (0, 4), (1, 4), (4, 3), (4, 4), (3, 4)], "hex": [(0, 0), (4, 0), (0, 4), (4, 4), (0, 1), (4, 3)],
             "oval": [(0, 0), (4, 0), (0, 4), (4, 4), (0, 1), (4, 1), (0, 3), (4, 3)]}
# name: (wax, emblem colour, ribbon, seal shape, 5x5 emblem map: e = emblem, s = wax)
OATHS = {
    "oath_vesper": ("#8a1830", "#f0d8a0", "#3a2c4a", "round", ["sssss", "esese", "seees", "ssess", "sssss"]),
    "oath_strigoi": ("#3c6a3a", "#c8f06a", "#7a5444", "oval", ["sssss", "seees", "eewee", "seees", "sssss"]),
    "oath_lilin": ("#5a3aa8", "#e8d8ff", "#d8a84a", "square", ["sssss", "seses", "seees", "ssess", "ssess"]),
    "oath_draugr": ("#3c4048", "#e8e4d4", "#2a2c34", "shield", ["sssss", "seees", "skeks", "seees", "ssess"]),
    "oath_frost": ("#3a6a98", "#f4fbff", "#8fc0e0", "hex", ["eseSe".lower(), "seees", "eeeee", "seees", "esese"]),
    "oath_moonhowl": ("#3a4888", "#d8e4ff", "#9fb0e8", "round", ["sees.".replace(".", "s"), "eesss", "eesss", "eesss", "sees" + "s"]),
    "oath_bloodmaw": ("#8a1218", "#f0c0a0", "#4a2a20", "square", ["esese", "esese", "esese", "seses", "sssss"]),
    "oath_thornhide": ("#4a7a2a", "#e8f0a0", "#8a6a3a", "oval", ["essse", "esese", "seees", "ssess", "ssess"]),
    "oath_dawn": ("#7a3a08", "#fff4c0", "#d8781c", "diamond", ["ssess", "seees", "eeeee", "seees", "ssess"]),
    "oath_gunwarden": ("#5a6272", "#e8e0c8", "#a8421c", "round", ["esese", "seees", "eesee", "seees", "esese"]),
    "oath_arcanum": ("#4a2a98", "#60f0e0", "#58e0d0", "diamond", ["ssess", "seses", "eewee", "seses", "ssess"]),
    "oath_nightblade": ("#2a2438", "#c8c0e8", "#6a6a88", "shield", ["essse", "seses", "ssess", "seses", "essse"]),
    "oath_bjorn": ("#7a4a22", "#e8d8b8", "#a02a1c", "hex", ["eeees", "eeees", "ssses", "ssses", "ssses"]),
}


# ---- the 13 oath silhouettes: each is built from a short geometry recipe (interior cells; the dark outline is added around them)
def box(x0, x1, y0, y1):
    return {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}


def disc(cx, cy, rx, ry):
    return {(x, y) for x in range(16) for y in range(16) if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0}


def sh_vesper():  # a rolled scroll: a tube with two big rolled ends, a ribbon round the middle and two tails
    ends = disc(3.5, 7.5, 1.9, 4.6) | disc(12.5, 7.5, 1.9, 4.6)
    P = box(4, 11, 5, 10) | ends
    return {"P": P, "D": ends, "R": box(7, 8, 4, 11) | {(6, 12), (9, 12), (6, 13), (9, 13), (7, 12), (8, 12)}, "seal": (5, 5)}


def sh_strigoi():  # a folded letter: a pointed flap, the wax seal on its tip and a long drip of wax running over the body and off the bottom
    P = box(3, 12, 7, 12) | {(x, y) for y, (a, b) in {2: (7, 8), 3: (6, 9), 4: (5, 10), 5: (4, 11), 6: (3, 12)}.items() for x in range(a, b + 1)}
    flap = {(x, y) for y in range(2, 7) for x in range(3, 13) if (x, y) in P}
    return {"P": P, "D": flap, "W": {(7, 10), (7, 11), (7, 12), (7, 13), (8, 12), (8, 11)}, "R": set(), "seal": (5, 4)}


def sh_lilin():  # a long thin rune strip hanging from a dowel, swallow-tailed
    P = box(4, 10, 4, 13) - {(7, 13), (7, 12), (6, 13), (8, 13)}
    return {"P": P, "K": box(2, 12, 2, 3), "R": {(7, 1), (8, 1)}, "seal": (5, 5)}


def sh_draugr():  # torn parchment: a burnt corner, a diagonal tear, bitten edges and a hole
    P = {(x, y) for x in range(2, 14) for y in range(2, 14) if 8 <= x + y <= 21}
    torn = {(5, 2), (6, 2), (10, 2), (11, 3), (13, 5), (13, 6), (12, 6), (13, 10), (12, 11), (11, 12), (8, 13), (9, 13), (9, 12), (4, 13), (3, 12), (2, 9),
            (2, 8), (3, 7)}
    P -= torn
    return {"P": P, "K": {(4, 4), (5, 4), (4, 5), (3, 5), (3, 6), (5, 3), (6, 3)}, "R": set(), "seal": (6, 5), "hole": {(11, 9)}}


def sh_frost():  # a curled scroll with icicles hanging off the lower edge
    P = box(2, 13, 2, 8)
    ice = {(3, 9), (3, 10), (3, 11), (3, 12), (6, 9), (6, 10), (6, 11), (9, 9), (9, 10), (9, 11), (9, 12), (9, 13), (12, 9), (12, 10), (12, 11),
           (4, 9), (11, 9), (7, 9), (5, 9), (8, 9), (10, 9)}
    return {"P": P, "D": box(2, 3, 2, 8), "K": ice, "R": set(), "seal": (6, 3)}


def sh_moonhowl():  # a parchment with a crescent bitten out of its right side
    P = box(2, 13, 2, 13) - disc(15.2, 7.5, 5.2, 5.8)
    return {"P": P, "R": set(), "seal": (3, 5)}


def sh_bloodmaw():  # a sheet raked by three claw wedges cut down from its top edge (slanting left), blood along them
    P = box(2, 13, 2, 13)
    widths = [3, 3, 2, 2, 1]
    cut = set()
    for a0 in (4, 8, 12):
        for d, w in enumerate(widths):
            x0 = a0 - 1 - d // 2
            cut |= {(x0 + k - (d // 2 if False else 0), 2 + d) for k in range(w)}
    P -= cut
    return {"P": P, "K": {(5, 8), (7, 8), (9, 8), (6, 9), (10, 10), (4, 7), (8, 9)}, "R": set(), "seal": (6, 7)}


def sh_thornhide():  # a pointed leaf with a midrib, pinned to an antler fork
    widths = {5: 2, 6: 3, 7: 4, 8: 5, 9: 5, 10: 5, 11: 4, 12: 3, 13: 2}
    P = {(x, y) for y, w in widths.items() for x in range(8 - w, 8 + w)} | {(7, 14), (8, 14)}
    fork = {(5, 1), (5, 2), (6, 2), (6, 3), (7, 4), (8, 4), (7, 3), (8, 3), (9, 3), (9, 2), (10, 2), (10, 1), (4, 3)}
    return {"P": P, "K": fork, "R": {(7, y) for y in range(5, 14)} | {(8, y) for y in range(5, 14)}, "seal": (5, 6)}


def sh_dawn():  # a square sheet with golden rays at the corners and the middle of each side
    P = box(4, 11, 4, 11)
    rays = {(3, 3), (2, 2), (12, 3), (13, 2), (3, 12), (2, 13), (12, 12), (13, 13), (7, 3), (8, 3), (7, 2), (8, 2), (7, 12), (8, 12), (7, 13), (8, 13),
            (3, 7), (3, 8), (2, 7), (2, 8), (12, 7), (12, 8), (13, 7), (13, 8)}
    return {"P": P, "K": rays, "R": set(), "seal": (5, 5)}


def sh_gunwarden():  # a ledger page with a toothed edge all round and punched holes on the left
    P = box(3, 12, 3, 12) | {(13, y) for y in (4, 6, 8, 10)} | {(x, 2) for x in (4, 6, 8, 10)} | {(x, 13) for x in (4, 6, 8, 10)}
    holes = {(4, 4), (4, 7), (4, 10)}
    return {"P": P - holes, "R": set(), "seal": (5, 5), "holes": holes}


def sh_arcanum():  # an eight pointed sheet: a square over a diamond
    P = box(4, 11, 4, 11) | {(x, y) for x in range(16) for y in range(16) if abs(x - 7.5) + abs(y - 7.5) <= 6.6}
    return {"P": P, "R": set(), "seal": (5, 5)}


def sh_nightblade():  # a narrow scroll lying like a dagger sheath, a cross guard at its upper end and two ties
    P = {(x, y) for x in range(2, 14) for y in range(2, 14) if abs(x + y - 15) <= 2 and abs(x - y) <= 7}
    guard = {(10, 2), (11, 3), (12, 4), (13, 5)}
    ties = {(x, y) for (x, y) in P if (x - y) in (-5, -4, 3, 4) and abs(x + y - 15) <= 1}
    return {"P": P, "K": guard, "R": ties, "seal": (5, 5)}


def sh_bjorn():  # a stretched hide with four stubby limbs, one torn short, tied cross-wise with sinew
    P = disc(7.5, 7.5, 5.6, 4.6) | box(2, 3, 2, 3) | box(12, 13, 11, 12) | box(2, 3, 12, 13) | {(12, 3), (13, 3), (13, 2)}
    P -= {(2, 8), (13, 8)}
    ties = {(x, y) for (x, y) in P if x == y or x + y == 15 or x + y == 14}
    return {"P": P, "R": ties, "seal": (5, 5)}


OATH_SHAPES = {"oath_vesper": sh_vesper, "oath_strigoi": sh_strigoi, "oath_lilin": sh_lilin, "oath_draugr": sh_draugr, "oath_frost": sh_frost,
               "oath_moonhowl": sh_moonhowl, "oath_bloodmaw": sh_bloodmaw, "oath_thornhide": sh_thornhide, "oath_dawn": sh_dawn,
               "oath_gunwarden": sh_gunwarden, "oath_arcanum": sh_arcanum, "oath_nightblade": sh_nightblade, "oath_bjorn": sh_bjorn}
# paper (or hide) colour and the accent material (K cells) per oath
OATH_MATERIAL = {"oath_vesper": ("#e6d6a8", "#6a4a2a"), "oath_strigoi": ("#dcc8a0", "#6a6a40"), "oath_lilin": ("#e8dcc0", "#8a6a3a"),
                 "oath_draugr": ("#d4c8a8", "#3a3430"), "oath_frost": ("#e8eef0", "#aee0f4"), "oath_moonhowl": ("#e0e0e8", "#9fb0e8"),
                 "oath_bloodmaw": ("#dcc8a4", "#a01018"), "oath_thornhide": ("#cfd8a0", "#8a6a3a"), "oath_dawn": ("#f4e6b4", "#f0c040"),
                 "oath_gunwarden": ("#d8d4c4", "#8a8f9a"), "oath_arcanum": ("#e4dcf0", "#7a5ad0"), "oath_nightblade": ("#cfc8d8", "#4a4658"),
                 "oath_bjorn": ("#a47c4c", "#d8ccae")}


def oath(name, wax, ink, ribbon, shape, emblem):
    shp = OATH_SHAPES[name]()
    paper, acc = OATH_MATERIAL[name]
    pal = palette(a=paper, f=wax, k=ribbon, p=acc, x="#3a2818" if name != "oath_bjorn" else "#2a1a0c")
    pal["w"] = hexrgb(ink)
    kind = {}
    for t in ("P", "D", "K", "R", "W"):
        for c in shp.get(t, ()):
            kind[c] = t
    # the seal body and emblem
    sx, sy = shp["seal"]
    trim = set(SEAL_TRIM[shape])
    seal = {}
    for r, row in enumerate(emblem):
        for c, ch in enumerate(row):
            if (c, r) not in trim:
                seal[(sx + c, sy + r)] = ("e" if ch == "e" else "s", c + r)
    cs = set(kind) | set(seal)
    xs = [x for x, _ in kind]
    ys = [y for _, y in kind]
    t0, span = min(x + y for x, y in kind), max(1, max(x + y for x, y in kind) - min(x + y for x, y in kind))
    g = [["."] * 16 for _ in range(16)]
    for (x, y), t in kind.items():
        u = (x + y - t0) / span
        if t in "PD":
            ch = "e" if u < 0.22 else ("d" if u < 0.45 else ("c" if u < 0.72 else "b"))
            if t == "D":
                ch = {"e": "d", "d": "c", "c": "b", "b": "a"}[ch]
        elif t == "K":
            ch = "s" if u < 0.3 else ("r" if u < 0.62 else "q")
        elif t == "R":
            ch = "n" if u < 0.3 else ("m" if u < 0.65 else "l")
        else:  # wax
            ch = "h" if u < 0.4 else "g"
        g[y][x] = ch
    for (x, y), (t, k) in seal.items():
        g[y][x] = "w" if t == "e" else ("h" if k <= 1 else ("i" if k <= 3 else ("g" if k <= 6 else "f")))
    for (x, y) in shp.get("hole", set()) | shp.get("holes", set()):
        g[y][x] = "."
    cs = {(x, y) for y in range(16) for x in range(16) if g[y][x] != "."}
    out = {(x + dx, y + dy) for (x, y) in cs for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))} - cs
    for (x, y) in out:
        if 0 <= x < 16 and 0 <= y < 16:
            g[y][x] = "x"
    ICONS[name] = lambda g=g, pal=pal: render(g, pal)


for _n, _a in OATHS.items():
    oath(_n, *_a)


# ------------------------------------------------------------------------------------------------------------------ gems
def gem(name, widths, top, pal, style="brilliant", girdle=None, flecks=()):
    """A gem from its half widths (row by row from `top`): lit crown, darker pavilion, a girdle line, one highlight and one shadow."""
    g = [["."] * 16 for _ in range(16)]
    n = len(widths)
    girdle = n // 2 - 1 if girdle is None else girdle
    for i, w in enumerate(widths):
        y = top + i
        for x in range(8 - w, 8 + w):
            left = x < 8
            if style == "cabochon":
                v = "d" if (left and i < n * 0.6) else ("c" if left else "b")
                if i == n - 1:
                    v = "a"
            elif style == "pearl":
                v = "d" if left else "c"
                if i > n * 0.6:
                    v = "c" if left else "b"
            elif style == "emerald":
                inner = (8 - w + 1) < x < (7 + w - 1) and 1 < i < n - 2
                v = ("e" if left else "d") if inner and i < n // 2 + 1 else ("d" if left else "c")
                if inner and i >= n // 2 + 1:
                    v = "c" if left else "b"
                if i >= n - 2:
                    v = "b" if left else "a"
            else:  # brilliant
                if i < girdle:
                    v = "d" if left else "c"
                    if x in (7, 8):
                        v = "e" if i == 0 or i == 1 else "d"
                elif i == girdle:
                    v = "e" if left else "d"
                else:
                    v = "c" if left else "b"
                    if x in (7, 8):
                        v = "c"
                    if i >= n - 2:
                        v = "b" if left else "a"
            g[y][x] = v
    for (y, x, ch) in flecks:
        if g[y][x] != ".":
            g[y][x] = ch
    # one highlight, one shadow
    hy = top + 1
    for x in range(16):
        if g[hy][x] != "." and x < 8:
            g[hy][x] = "w"
            break
    ICONS[name] = lambda g=g, pal=pal: render(outline(g), pal)


gem("hemolite", [1, 1, 2, 3, 4, 5, 5, 5, 5, 4, 3, 2], 2, palette(a="#c01828", x="#3a0810"), "brilliant", girdle=5)
gem("cinder_opal", [3, 4, 5, 5, 5, 5, 5, 5, 4, 3], 3, palette(a="#f08a2a", f="#ffd24a", k="#58c8c8", x="#5a2208"), "cabochon",
    flecks=[(5, 5, "g"), (6, 6, "g"), (7, 10, "m"), (9, 7, "h"), (5, 10, "h"), (8, 4, "m")])
gem("royal_garnet", [3, 4, 4, 4, 4, 4, 4, 4, 4, 3], 3, palette(a="#d02a5a", x="#401020"), "emerald")
gem("spiritstone", [2, 3, 4, 5, 5, 5, 5, 5, 4, 3, 2], 2, palette(a="#aeb8d8", f="#e8f4ff", x="#3a4260"), "pearl",
    flecks=[(5, 6, "g"), (6, 7, "h"), (7, 8, "h"), (8, 9, "g"), (9, 9, "g")])
gem("iolite", [3, 4, 5, 5, 4, 4, 3, 3, 2, 2, 1, 1], 2, palette(a="#6a3ec0", x="#1c0c40"), "brilliant", girdle=2)

# ------------------------------------------------------------------------------------------------------------------ bottles
def vessel(name, fn, glass="#a8c4e0", liquid="#d02a4a", cork="#a8743a", label="#e8dcc0", x="#2c3a58", relit=True):
    pal = palette(a=glass, f=liquid, k=label, p=cork, x=x)
    g = [["."] * 16 for _ in range(16)]
    for y in range(16):
        for xx in range(16):
            t = fn(xx, y)
            if t == ".":
                continue
            left = xx < 8
            ch = {"G": "d" if left else "b", "g": "e" if left else "c", "A": "e", "L": "h" if left else "g", "l": "i" if left else "h",
                  "K": "r" if left else "q", "k": "t" if left else "r", "M": "m" if left else "l", "X": "x", "P": "q" if left else "p"}.get(t, t)
            g[y][xx] = ch
    ICONS[name] = lambda g=g, pal=pal: render(outline(g), pal)


def _tube(x, y):
    if 6 <= x <= 9 and 1 <= y <= 2:
        return "K"
    if 5 <= x <= 10 and 3 <= y <= 13:
        inside = 6 <= x <= 9 and y <= 12
        if y == 13 and x in (5, 10):
            return "."
        if not inside:
            return "G"
        if y >= 6:
            return "l" if x == 6 and y < 12 else "L"
        return "A"
    if 6 <= x <= 9 and y == 14:
        return "G"
    return "."


vessel("antivenom_vial", _tube, liquid="#46d070")


def _round(x, y):
    if 6 <= x <= 9 and 1 <= y <= 2:
        return "K"
    if 6 <= x <= 9 and 3 <= y <= 5:
        return "G" if x in (6, 9) else "A"
    d = ((x - 7.5) ** 2 + (y - 10.0) ** 2) ** 0.5
    if d <= 4.7 and y >= 5:
        if d > 3.5:
            return "G"
        if y >= 9:
            return "l" if (x, y) in ((5, 10), (5, 11), (6, 9)) else "L"
        return "A"
    return "."


vessel("rosewater_vial", _round, liquid="#f08aa8", cork="#d0a050")


def _jar(x, y):
    if 5 <= x <= 10 and 1 <= y <= 2:
        return "M" if y == 1 else "K"
    if 5 <= x <= 10 and y == 3:
        return "P" if x in (6, 7, 8, 9) else "K"
    if 4 <= x <= 11 and y == 4:
        return "G"
    if 3 <= x <= 12 and 5 <= y <= 13:
        edge = x in (3, 12) or y in (5, 13)
        if (x in (3, 12)) and y in (5, 13):
            return "."
        if edge:
            return "G"
        if y >= 8:
            return "w" if (x, y) in ((7, 10), (8, 10), (7, 11)) else ("l" if x < 6 else "L")
        return "A"
    return "."


vessel("garlic_flask", _jar, liquid="#e8d8a0", cork="#9a7a48", label="#f2ecdc")


def _flask(x, y):
    if 6 <= x <= 9 and 1 <= y <= 2:
        return "K"
    if 6 <= x <= 9 and 3 <= y <= 5:
        return "G" if x in (6, 9) else "A"
    if y >= 6:
        half = 2 + (y - 6) * 0.55
        if abs(x - 7.5) <= half and y <= 14:
            edge = abs(x - 7.5) > half - 1.1 or y == 14
            if edge:
                return "G"
            if y >= 9:
                return "l" if x < 6 and y < 13 else "L"
            return "A"
    return "."


vessel("wolfsbane_flask", _flask, liquid="#6a5ae0")


def _longneck(x, y):
    if 6 <= x <= 9 and 1 <= y <= 3:
        return "M" if y < 3 else "G"
    if 7 <= x <= 8 and 4 <= y <= 6:
        return "G"
    if y == 7 and 6 <= x <= 9:
        return "G"
    if 4 <= x <= 11 and 8 <= y <= 14:
        if (x in (4, 11)) and y in (8, 14):
            return "."
        if x in (4, 11) or y in (8, 14):
            return "G"
        return "w" if (x, y) == (5, 10) else ("l" if x < 6 else "L")
    return "."


vessel("vampire_oil", _longneck, liquid="#8a1428", label="#7a1020", cork="#8a1428")


def _gourd(x, y):
    d1 = ((x - 7.5) ** 2 + (y - 5.0) ** 2) ** 0.5
    d2 = ((x - 7.5) ** 2 + (y - 10.3) ** 2) ** 0.5
    if 6 <= x <= 9 and y in (1, 2):
        return "K"
    inside = d1 <= 2.6 or d2 <= 4.8
    if inside:
        if y in (7, 8) and abs(x - 7.5) <= 4:
            return "k" if x % 2 else "K"
        return "P" if x < 8 else "p"
    return "."


def _gourd_paint():
    pal = palette(p="#a0683a", f="#e8b050", k="#6a4220", x="#2a1608")
    g = [["."] * 16 for _ in range(16)]
    for y in range(16):
        for xx in range(16):
            t = _gourd(xx, yy := y)
            if t == ".":
                continue
            left = xx < 8
            lit = (xx + y) < 12
            ch = {"K": "k", "k": "m", "P": "s" if lit else "r", "p": "q" if y > 10 else "r"}.get(t, t)
            g[y][xx] = ch
    for (y, xx) in ((6, 7), (6, 8), (9, 4), (11, 11)):
        pass
    for xx in range(5, 11):  # the strap stitches
        g[7][xx] = "q" if xx % 2 else "s"
    ICONS["beast_oil"] = lambda g=g, pal=pal: render(outline(g), pal)


_gourd_paint()


def _prism(x, y):
    if 5 <= x <= 10 and y in (2, 14):
        return "P"
    if 4 <= x <= 11 and 3 <= y <= 13:
        if (x in (4, 11)) and y in (3, 13):
            return "."
        if x in (4, 11):
            return "G"
        if x in (7, 8):
            return "w" if (y in (5, 6)) else ("L" if y > 5 else "A")
        return "l" if x < 7 else "L"
    return "."


vessel("void_oil", _prism, glass="#8aa0c8", liquid="#8a3ee0", cork="#6a7488")


def _stout(x, y):
    if 5 <= x <= 10 and 1 <= y <= 2:
        return "K"
    if 4 <= x <= 11 and y in (3, 4):
        return "G" if (x in (4, 11) or y == 3) else "A"
    if 2 <= x <= 13 and 5 <= y <= 14:
        if x in (2, 13) and y in (5, 14):
            return "."
        if x in (2, 13) or y in (5, 14):
            return "G"
        if 6 <= x <= 9 and 8 <= y <= 12:  # a bone label with a skull
            if (x, y) in ((7, 10), (9, 10)) or (x, y) == (8, 12) or (x, y) == (7, 12):
                return "X"
            return "M"
        return "l" if x < 5 else "L"
    return "."


vessel("necrophage_oil", _stout, liquid="#6ab030", cork="#a8743a")

# ------------------------------------------------------------------------------------------------------------------ ingots
INGOT_ROWS = [  # t top face, f front face, s right end face; vanilla oblique bar, 15 x 11
    "................",
    "................",
    "........tttttt..",
    "......ttttttttss",
    "....ttttttttttss",
    "..ttttttttttttss",
    ".fffffffffffsss.",
    ".fffffffffffss..",
    ".ffffffffffss...",
    ".fffffffffsss...",
    ".fffffffffss....",
    "..fffffffss.....",
    "................",
    "................",
    "................",
    "................",
]


def ingot(name, top, front, mark, x="#2a2c34", kind="plain"):
    pal = palette(a=top, f=front, k=mark, x=x)
    g = [list(r) for r in INGOT_ROWS]
    for y in range(16):
        for xx in range(16):
            t = g[y][xx]
            if t == "t":
                g[y][xx] = "e" if (xx - 2 * (5 - y)) < 8 else "d"
                if y == 5 and xx < 12:
                    g[y][xx] = "e"
            elif t == "f":
                g[y][xx] = "d" if y == 6 else ("c" if y < 9 else "b")
                g[y][xx] = {"d": "i", "c": "h", "b": "g"}[g[y][xx]]
                if xx == 1:
                    g[y][xx] = "j"
            elif t == "s":
                g[y][xx] = "b" if xx < 14 else "a"
                if y > 7:
                    g[y][xx] = "a"
    if kind == "seal":  # a stamped round seal on the front face
        for (y, xx, ch) in ((8, 5, "m"), (8, 6, "n"), (9, 5, "l"), (9, 6, "m"), (9, 7, "l"), (8, 7, "l")):
            g[y][xx] = ch
    elif kind == "rune":  # a cracked rune line on the front face
        for (y, xx, ch) in ((7, 4, "m"), (8, 5, "m"), (9, 6, "l"), (10, 5, "l"), (8, 8, "l")):
            g[y][xx] = ch
    elif kind == "plain":  # hallmark dashes
        for (y, xx, ch) in ((8, 4, "l"), (8, 5, "l"), (8, 7, "l"), (9, 4, "m")):
            g[y][xx] = ch
    g = [r[1:] + ['.'] for r in g]
    ICONS[name] = lambda g=g, pal=pal: render(outline(g), pal)


ingot("silver_ingot", "#c4ccd8", "#7a86a0", "#eef4ff", kind="plain")
ingot("vermilion_ingot", "#e8643a", "#a02a1c", "#ffd8a8", kind="seal")
ingot("gehenite_ingot", "#6a4a98", "#2a1c40", "#d06af0", kind="rune")

# ------------------------------------------------------------------------------------------------------------------ smithing templates
def plaque(name, widths, body, border, emb, embrows, top=1, x="#14121c"):
    pal = palette(a=body, f=border, k=emb[0] if isinstance(emb, tuple) else emb, p=emb[1] if isinstance(emb, tuple) else emb, x=x)
    g = [["."] * 16 for _ in range(16)]
    n = len(widths)
    for i, w in enumerate(widths):
        y = top + i
        for xx in range(8 - w, 8 + w):
            left = xx < 8
            edge = xx in (8 - w, 7 + w) or i in (0, n - 1) or (i + 1 < n and w > widths[i + 1] and abs(xx - 7.5) > widths[i + 1] - 0.5) or (i > 0 and w > widths[i - 1] and abs(xx - 7.5) > widths[i - 1] - 0.5)
            if edge:
                g[y][xx] = "i" if (left and i < n * 0.6) else ("g" if not left or i >= n * 0.6 else "h")
            else:
                g[y][xx] = "c" if left else "b"
                if i == 1:
                    g[y][xx] = "d"
    for r, row in enumerate(embrows):
        for c, ch in enumerate(row):
            if ch != ".":
                g[embrows_top[name] + r][8 - len(row) // 2 + c] = ch
    ICONS[name] = lambda g=g, pal=pal: render(outline(g), pal)


embrows_top = {"ascendant_upgrade_template": 5, "eternal_upgrade_template": 5, "exalted_upgrade_template": 5, "pact_upgrade_template": 5}
plaque("ascendant_upgrade_template", [5, 6, 6, 6, 6, 6, 6, 6, 5, 5, 4, 3, 2, 1], "#3a2c28", "#d88a30", ("#f08a2a", "#ffd24a"), ["..l..", ".lmm.", "lmnnm", "lmnom", ".lmm."])
plaque("eternal_upgrade_template", [3, 5, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 5], "#242028", "#e8c050", ("#e8c050", "#fff0a0"), [".lll.", "lm.ml", "m...m", "lm.ml", ".lll."])
plaque("exalted_upgrade_template", [3, 4, 5, 6, 6, 6, 6, 6, 6, 6, 6, 5, 4, 3], "#241c3a", "#8a6ae8", ("#a060f0", "#e0b8ff"), ["..n..", ".nmn.", "nmomn", ".nmn.", "..n.."])
plaque("pact_upgrade_template", [6, 6, 5, 5, 6, 6, 6, 6, 5, 5, 6, 6, 6, 6], "#2c2428", "#9a9aa8", ("#d0283a", "#ff7a86"), ["m...m", ".mnm.", "..n..", ".mnm.", "m...m"])


# ------------------------------------------------------------------------------------------------------------------ crowns
# thorn_diadem: a thin circlet of vine with thorns of unequal height and a rosebud in the middle
THORN_CROWN = [
    ".......s",
    "......ss",
    "..k...ts",
    "..k.k..t",
    ".kk.kk.k",
    ".kk.kkkk",
    "kkd.kdkd",
    "dcdcdcdc",
    "bcbcbcbc",
]
icon("thorn_diadem", palette(a="#6a8a3a", k="#7a5a3a", p="#e0508a", x="#1c2a10"),
     [r.replace("s", "s").replace("t", "r") for r in THORN_CROWN], half=True, oy=4)
# fang_crown: a bone band with long fangs pointing up, the middle one tallest
FANG = [
    ".......l",
    ".......l",
    "......ll",
    "..l...ll",
    "..l..lll",
    ".ll..lmm",
    ".lll.lmm",
    "llmllmmm",
    "mmmmmmmm",
    "kmnmnmnm",
    ".kkkkkkk",
]
icon("fang_crown", palette(f="#c82a2a", k="#e8dec0", x="#3a2a20"), FANG, half=True, oy=3)
# eternal_crown: tall gilded crown, a cross finial, arches and a jewelled band
ETERNAL = [
    ".......i",
    ".....iii",
    ".......i",
    ".......j",
    "..i..i.j",
    "..j..jjj",
    ".jjjjjjj",
    "jjjhjhjh",
    "jhhhhhhh",
    "hgmgmgmg",
    "ggggggff",
]
icon("eternal_crown", palette(f="#e8b83c", k="#c8204a", x="#4a2c08"), ETERNAL, half=True, oy=3)

# ------------------------------------------------------------------------------------------------------------------ key
# pilgrim_key: a cross-shaped bow, a long shaft with a ring collar and a toothed bit
KEY = [
    ".......dd.......",
    ".......dc.......",
    "....ddddcccc....",
    "....dccccccb....",
    ".......dc.......",
    ".......dc.......",
    ".......cb.......",
    "......dddb......",
    "......cccb......",
    ".......cb.......",
    ".......cb.......",
    ".......cbdd.....",
    ".......cbcc.....",
    ".......cb.......",
    ".......cbdd.....",
    ".......bb.......",
]
icon("pilgrim_key", palette(a="#c89a3a", x="#3a2408"), KEY, ox=0, oy=0)

# ------------------------------------------------------------------------------------------------------------------ charms
def _charm(name, rows, pal, **kw):
    icon(name, pal, rows, **kw)


# cinder_charm: an ember inside a small iron cage hung from a ring
CINDER = [
    ".......e",
    "......e.",
    "......e.",
    ".....kkk",
    "....kfgk",
    "...kfghk",
    "...kghik",
    "...kghik",
    "...kfghk",
    "....kfgk",
    ".....kkk",
    "......kk",
]
CINDER = [r.replace("e", "m") for r in CINDER]
icon("cinder_charm", palette(a="#8a8fa0", f="#f06a1a", k="#4a4e5a", p="#6a6e7a", x="#1c1c24"), [r.replace("m", "d") for r in CINDER], half=True, oy=2)
# garlic_charm: a garlic bulb on a string, a papery skin and cloves
GARLIC = [
    ".......c",
    ".......d",
    "......dd",
    ".....ddc",
    "....deec",
    "...deeec",
    "..deeeec",
    "..deeccb",
    "..eecccb",
    "...ecccb",
    "....bbbb",
]
icon("garlic_charm", palette(a="#e8e0d0", f="#7a5a3a", x="#4a4034"), GARLIC, half=True, oy=3)
# grave_charm: a tiny arched gravestone with a cross on a cord
GRAVE = [
    ".......m",
    "......m.",
    "......m.",
    ".....ddd",
    "...ddccc",
    "..dcccca",
    "..dcaaaa",
    "..dcccca",
    "..dcccca",
    "..dccccb",
    "..bbbbbb",
]
icon("grave_charm", palette(a="#8a96a0", k="#4a3a2c", x="#1c242c"), GRAVE, half=True, oy=2)
# veil_charm: a folded veil of lace, a diamond with scalloped edges and a tassel
VEIL = [
    ".......d",
    "......dd",
    ".....ddc",
    "....dcc.",
    "...dcc.c",
    "..dc.cc.",
    ".dc.ccc.",
    "..dcc.cc",
    "...dcc.c",
    "....cc.b",
    ".....bbb",
    ".......f",
    "......fg",
]
icon("veil_charm", palette(a="#dcd4f0", f="#c8a04a", x="#3a3258"), VEIL, half=True, oy=2)
# vein_charm: a heart wrapped in a knot of red veins on a cord
VEIN = [
    "......mm",
    ".....m..",
    "..cc.dcc",
    ".cddcdcc",
    ".cdeecce",
    ".cdecccc",
    "..cdcccb",
    "...cdccb",
    "....ccbb",
    ".....cbb",
    "......bb",
]
icon("vein_charm", palette(a="#c02a3a", k="#4a2a2a", x="#2a0810"), VEIN, half=True, oy=3)


# ------------------------------------------------------------------------------------------------------------------ more gems and cores
gem("bloodstone", [2, 3, 4, 5, 5, 5, 5, 4, 3, 2], 3, palette(a="#2a5a3a", f="#c02a2a", x="#0c1c12"), "cabochon",
    flecks=[(5, 6, "g"), (6, 9, "h"), (8, 5, "g"), (7, 7, "f"), (9, 9, "f")])
gem("nyx_tear", [1, 2, 3, 4, 4, 5, 5, 5, 4, 3, 2], 2, palette(a="#2a3a78", f="#9ab0ff", x="#080c24"), "pearl",
    flecks=[(8, 7, "g"), (9, 8, "g")])
gem("sunstone", [2, 4, 5, 5, 5, 5, 5, 4, 2], 3, palette(a="#f0b020", x="#6a3c04"), "emerald")
gem("eclipse_shard", [1, 1, 2, 2, 3, 3, 3, 2, 2, 1], 3, palette(a="#5a3aa8", f="#e8d8ff", x="#100828"), "brilliant", girdle=4)
gem("umbral_quartz", [1, 2, 2, 3, 3, 3, 3, 3, 2, 1], 3, palette(a="#7a7090", x="#1a1624"), "brilliant", girdle=3)


def write(out=None, names=None):
    out = Path(out) if out else ITEM
    out.mkdir(parents=True, exist_ok=True)
    n = 0
    for name, fn in sorted(ICONS.items()):
        if names and name not in names:
            continue
        Image.fromarray(fn(), "RGBA").save(out / f"{name}.png")
        n += 1
    return n


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--list" in args:
        print("\n".join(sorted(ICONS)))
        raise SystemExit
    out = args[args.index("--out") + 1] if "--out" in args else None
    names = {a for a in args if not a.startswith("--") and a != out}
    print(f"icons_pass5: {write(out, names or None)} icons written")
