"""Roof tiles (39 shingle faces) and roof trims (13) of the final block pass.

The first pass laid the same offset rectangles in every faction and put one accent tile in each (which the repetition metric reads
as a loud spot). Here every faction has its own tile *shape* (slate, round scale, pointed, wooden shake, barrel pan, slab) laid in
staggered courses the way vanilla lays stone_bricks, per tile tone only (no accent tile), and its own trim profile (cove, zigzag,
scallop, fang, icicle, rope, studs, dentils, planks). Palettes come from the untouched art in tools/density_base.
"""
import zlib

import numpy as np

import masonry
from finish_lib import S, hexrgb, rng_for, to_u8

SPECS = {}
F13 = "arcanum bjorn bloodmaw dawn draugr frost gunwarden lilin moonhowl nightblade strigoi thornhide vesper".split()

SHAPE = {"vesper": "scale", "strigoi": "point", "lilin": "scale2", "draugr": "slab", "frost": "shake", "moonhowl": "shake2", "bloodmaw": "plate",
         "thornhide": "bark", "dawn": "pan", "gunwarden": "seam", "arcanum": "scale3", "nightblade": "point2", "bjorn": "shake3"}
TRIM = {"dawn": "cove", "bjorn": "zig", "vesper": "scallop", "strigoi": "fang", "lilin": "rope", "draugr": "stud", "frost": "icicle", "moonhowl": "dentil",
        "bloodmaw": "claw", "thornhide": "vine", "gunwarden": "rivet", "arcanum": "scallop2", "nightblade": "zig2"}


# identity colours of the roofs (body, joint). The first pass read them from the old art, which for several factions picked the wood or
# the snow cap instead of the tile.
ROOF = {"vesper": ("#5a5468", "#26222e"), "strigoi": ("#4a6a44", "#1a2a1c"), "lilin": ("#5a46a0", "#221838"), "draugr": ("#5c564c", "#25221d"),
        "frost": ("#7b95b0", "#34465c"), "moonhowl": ("#5a6590", "#232a44"), "bloodmaw": ("#a05632", "#42200f"), "thornhide": ("#8a7a34", "#3a3214"),
        "dawn": ("#d2a84c", "#7a5a20"), "gunwarden": ("#6c7c92", "#2c3644"), "arcanum": ("#22666e", "#0e2c34"), "nightblade": ("#34345a", "#121224"),
        "bjorn": ("#7e4e2c", "#331e10")}


TRIM_PAL = {"vesper": "#5a3a48", "strigoi": "#4c4a36", "lilin": "#5a4480", "draugr": "#625448", "frost": "#7488a0", "moonhowl": "#58628a", "bloodmaw": "#7a4228",
            "thornhide": "#6a5a30", "dawn": "#cfa650", "gunwarden": "#5c4c42", "arcanum": "#2f6a72", "nightblade": "#3c3c60", "bjorn": "#7a4e2c"}


def pal_of(name):
    f = name.split("_")[0]
    if name.endswith("roof_trim"):
        b = hexrgb(TRIM_PAL[f])
        return {"body": b, "mortar": b * 0.38}
    f = name.split("_")[0]
    body, mortar = ROOF[f]
    return {"body": hexrgb(body), "mortar": hexrgb(mortar)}


def tn(col, k):
    return masonry.tone(col, k, 4.0, 0.075, 10.0)


def course(img, covered, rng, pal, y0, h, tiles, shape, off_k=(-1, 0, 0, 1)):
    """Paint one course: tiles = [(x0, w), ...] on the torus. shape picks the lower edge and the lit sides."""
    for (x0, w) in tiles:
        kt = int(rng.choice(off_k))
        c = (w - 1) / 2
        drop_j = int(rng.integers(0, 2))
        for u in range(w):
            if shape in ("scale", "scale2", "scale3"):
                prof = {"scale": 0.5, "scale2": 0.62, "scale3": 0.38}[shape]
                drop = int(round(((abs(u - c) / (c + 0.5)) ** 2) * h * prof))
            elif shape in ("point", "point2"):
                drop = int(round(abs(u - c) / (c + 0.5) * h * (0.7 if shape == "point" else 0.55)))
            elif shape in ("shake", "shake2", "shake3"):
                drop = (1 if (u * 7 + x0 * 3) % 5 == 0 else 0) + drop_j * (1 if u % 3 == 0 else 0)
            elif shape == "bark":
                drop = (1 if (u + x0) % 4 in (0, 3) else 0)
            else:
                drop = 0
            bottom = h - 1 - drop  # last filled row (inclusive) is bottom - 1; the row `bottom` is the edge shade
            for v in range(h):
                if v > bottom:
                    continue
                if shape in ("slate", "slab", "plate", "seam", "pan") and (u == w - 1 or v == h - 1):
                    continue  # mortar on the right and below
                yy, xx = (y0 + v) % S, (x0 + u) % S
                k = kt
                if v == 0:
                    k += 1
                if u == 0:
                    k += 1
                if v == bottom:
                    k -= 1
                if u == w - 1:
                    k -= 1
                if shape in ("seam", "pan") and u in (w // 2,):
                    k -= 1 if shape == "seam" else 0
                img[yy, xx] = tn(pal["body"], int(np.clip(k, -2, 2)))
                covered[yy, xx] = True


def tiles_row(rng, widths, y_off, jitter=False):
    """Tile cells covering exactly 16 px, starting at x offset y_off; widths cycle."""
    out = []
    x = y_off
    i = 0
    total = 0
    while total < S:
        w = min(widths[i % len(widths)], S - total)
        if S - total - w in (1, 2) and w > 3:  # never leave a 1-2 px sliver
            w = S - total
        out.append((x % S, w))
        x += w
        total += w
        i += 1
    return out


COURSES = {
    "scale": ([5, 5, 6], [8], [0, 4, 1]), "scale2": ([5, 5, 6], [6, 5, 5], [0, 3, 1]), "scale3": ([5, 5, 6], [8], [0, 4, 0]),
    "point": ([5, 5, 6], [8], [0, 4, 0]), "point2": ([4, 4, 4, 4], [8], [0, 4, 0, 4]),
    "slab": ([8, 8], [9, 7], [0, 4]), "plate": ([5, 5, 6], [10, 6], [0, 5, 2]),
    "shake": ([4, 4, 4, 4], [3, 5, 4, 4], [0, 2, 1, 3]), "shake2": ([5, 5, 6], [4, 3, 5], [0, 3, 1]), "shake3": ([4, 4, 4, 4], [5, 3, 4, 4], [0, 3, 2, 1]),
    "bark": ([5, 5, 6], [4, 5, 3, 4], [0, 2, 1]), "seam": ([16], [16], [0]), "pan": ([8, 8], [4], [0, 2]),
}


def build(name, shape, kind="side"):
    rng = rng_for(name)
    pal = pal_of(name)
    pal = dict(pal, mortar=masonry.soften(pal["mortar"], pal["body"], 46.0))
    mortar = pal["mortar"]
    img = np.tile(mortar, (S, S, 1)).astype(float)
    covered = np.zeros((S, S), bool)
    hs, widths, offs = COURSES[shape]
    if kind == "top":
        hs = [8, 8]
        widths = [max(6, w * 2 - 1) if w < 8 else w for w in widths][:3] or [8]
        offs = [0, 4]
    elif kind == "butt":
        hs = [5, 5, 6]
        offs = [(o + 2) % 8 for o in offs[:3]] + [1, 3, 5]
        offs = offs[:3]
    if shape == "seam":  # standing-seam panels: tall panels with a raised seam every 8 px and a rivet line
        for x in range(S):
            for y in range(S):
                k = 0
                t = x % 8
                if t == 0:
                    k = 1
                elif t == 7:
                    k = -2
                elif t == 6:
                    k = -1
                if y % 8 == 0:
                    k += 1
                if y % 8 == 7:
                    k -= 1
                img[y, x] = tn(pal["body"], int(np.clip(k, -2, 2)))
                covered[y, x] = True
        return finish(img, covered, pal)
    if shape == "pan":  # barrel tiles: ribs 4 px wide (lit, mid, mid, shade) in courses of 8, the next course half a rib over
        y = 0
        for ci, h in enumerate(hs):
            sh = (ci % 2) * 2
            kt = int(rng.choice([-1, 0, 0, 1]))
            for v in range(h):
                for x in range(S):
                    t = (x + sh) % 4
                    k = {0: 1, 1: 0, 2: 0, 3: -2}[t] + kt
                    if v == 0:
                        k += 1
                    if v == h - 1:
                        k = -2
                    if v == h - 2:
                        k -= 1
                    img[(y + v) % S, x] = tn(pal["body"], int(np.clip(k, -2, 2)))
                    covered[(y + v) % S, x] = True
            y += h
        return finish(img, covered, pal)
    y = 0
    for ci, h in enumerate(hs):
        tl = tiles_row(rng, widths, offs[ci % len(offs)])
        course(img, covered, rng, pal, y, h, tl, shape)
        y += h
    return finish(img, covered, pal)


def finish(img, covered, pal):
    # shadow cast by a course on the one below: the uncovered pixel under a tile is a step darker than the joint
    out = img.copy()
    for yy in range(S):
        for xx in range(S):
            if not covered[yy, xx] and covered[(yy - 1) % S, xx]:
                out[yy, xx] = tn(pal["mortar"], -0.6)
    return to_u8(out)


# ------------------------------------------------------------------------------------------------------------------ trims
def trim_face(name, kind):
    """A trim board seen from the front: a flat board (rows 0..) with a profile along its lower edge; the profile is what differs."""
    rng = rng_for(name)
    pal = pal_of(name)
    body, gap = pal["body"], masonry.soften(pal["mortar"], pal["body"], 42.0)
    img = np.tile(gap, (S, S, 1)).astype(float)

    def put(y, x, k):
        img[y % S, x % S] = tn(body, int(np.clip(k, -2, 2)))

    top = 10  # rows 0..top-1 are the board; the profile hangs below it
    for y in range(top):
        for x in range(S):
            k = 0
            if y == 0:
                k = 1
            elif y == top - 1:
                k = -2
            elif y == top - 2:
                k = -1
            put(y, x, k)
    grain = int(rng.integers(0, 4))
    for y in range(2, top - 2):  # long grain runs, one step lighter or darker, never speckle
        if (y + grain) % 3 == 0:
            x0 = int(rng.integers(0, S))
            for i in range(int(rng.integers(5, 9))):
                put(y, x0 + i, -1 if y % 2 else 1)
    if kind == "cove":  # a thin dark cove line and a lit fillet along the lower edge
        for x in range(S):
            put(top, x, 1)
            put(top + 1, x, -1)
            put(top + 2, x, 0)
            img[(top + 3) % S, x] = tn(gap, 0)
    elif kind in ("zig", "zig2"):  # a zigzag band cut into the board
        step = 4 if kind == "zig" else 3
        for x in range(S):
            t = (x % (2 * step))
            d = t if t < step else 2 * step - t - 1
            put(top + d // (1 if kind == "zig" else 1), x, -1 if kind == "zig" else -2)
            for yy in range(top, top + d // 1):
                put(yy, x, 0 if kind == "zig" else 1)
    elif kind in ("scallop", "scallop2"):
        w = 4 if kind == "scallop" else 8
        for x in range(S):
            c = (x % w) - (w - 1) / 2
            depth = int(round(max(0.0, 1 - (abs(c) / (w / 2)) ** 2) * (3 if w == 4 else 5)))
            for yy in range(top, top + depth):
                put(yy, x, 0 if yy < top + depth - 1 else -1)
    elif kind in ("fang", "icicle"):
        pts = [3, 11] if kind == "fang" else [1, 5, 8, 12, 14]
        lens = [5, 5] if kind == "fang" else [3, 5, 2, 4, 3]
        for (px, ln) in zip(pts, lens):
            for i in range(ln):
                half = max(0, (ln - i) // 2 if kind == "fang" else (1 if i < ln - 2 else 0))
                for dx in range(-half, half + 1):
                    k = 1 if dx < 0 else (-1 if dx > 0 else 0)
                    put(top + i, px + dx, k)
    elif kind in ("rope", "vine"):
        pitch = 4 if kind == "rope" else 5
        for x in range(S):
            for yy in range(top, top + 3):
                ph = (x + (yy - top) * (1 if kind == "rope" else -1)) % pitch
                put(yy, x, 1 if ph < pitch // 2 else -1)
        for x in range(0, S, pitch):
            put(top + 1, x, 2)
    elif kind in ("stud", "rivet"):
        for x in range(2 if kind == "stud" else 1, S, 8 if kind == "stud" else 5):
            xs = [x, x + 1] if kind == "stud" else [x]
            for xx in xs:
                put(top - 5, xx, 2)
                put(top - 4, xx, 0)
            put(top - 4, xs[-1] + 1, -2) if kind == "stud" else None
    elif kind == "dentil":
        for x in range(0, S, 4):
            for yy in range(top, top + 3):
                for dx in range(2):
                    put(yy, x + dx, 1 if dx == 0 else -1)
    elif kind == "claw":  # three diagonal gouges across the board
        for sx in (2, 7, 12):
            for i in range(5):
                put(2 + i, sx + i // 2, -2)
    return to_u8(img)


for _f in F13:
    SPECS[f"{_f}_shingle"] = (lambda n=f"{_f}_shingle", s=SHAPE[_f]: build(n, s, "side"))
    SPECS[f"{_f}_shingle_top"] = (lambda n=f"{_f}_shingle_top", s=SHAPE[_f]: build(n, s, "top"))
    SPECS[f"{_f}_shingle_butt"] = (lambda n=f"{_f}_shingle_butt", s=SHAPE[_f]: build(n, s, "butt"))
    SPECS[f"{_f}_roof_trim"] = (lambda n=f"{_f}_roof_trim", t=TRIM[_f]: trim_face(n, t))
