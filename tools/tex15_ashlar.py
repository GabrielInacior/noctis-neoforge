"""Round fifteen, court ashlar (20/12/2026): twelve societies, twelve different masonries (nightblade's herringbone is kept).

Round twelve gave ten of the thirteen court ashlars ONE layout (a long lintel slab with the emblem carved into it over a course of two blocks) in ten
colours, and the lit rim round the slab made a grid of plaques on a wall.  This pass draws each society's wall as its own bond, in vanilla's brick
craft (1 px joint at the right and the bottom of every stone, a lit top and left edge one tone up), with the joint at 0.68 of the body (owner feedback
20/12: 0.62 to 0.75), the emblem set into the stone as an inlay or a carved mark (one per tile, never in a frame) and every period dividing 16:

    arcanum    a frieze: two courses of 8 blocks round a band of long runic slabs, a teal rune diamond every 8 px
    bjorn      river-boulder rubble (seven cells on a torus, no straight joint), a wolf paw scratched into one boulder
    bloodmaw   crazy paving: a guillotine split into eleven unequal slabs, bone chips, one red stain
    dawn       marble tiles 8 x 8 in straight bond, a gold lozenge on two of the four, one pale vein
    draugr     two huge slabs a course, the second course shifted, a hairline fissure crossing both with a pale ember in it
    frost      stack bond of tall narrow blocks, every column cut at its own heights, icicles hanging from three joints
    gunwarden  courses of squared blocks held by an iron strap two rows high with a copper rivet every 4 px
    lilin      overlapping scales: rounded cells of 8 x 4 offset by half, a violet crescent on one scale
    moonhowl   pillow blocks 8 x 8 in stack bond (chamfered corners), a moon disc on one and silver flecks
    strigoi    Flemish bond (stretcher, header, stretcher in each course), a blood drip from two joints
    thornhide  coursed random rubble with moss lying on the tops of the stones and one root
    vesper     basket weave: pairs of horizontal and vertical slabs in a checker, a gilt stud in one joint

    python tools/tex15_ashlar.py [--out DIR] [name ...]

Run AFTER tex12_bricks.py (same names, this wins).  Deterministic (seeded).
"""
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex12_kit as K

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"


# ---------------------------------------------------------------------------------------------------------------------------------- layouts (label grids)
def rects(rs):
    """rs: [(x, y, w, h)] wrapping on the tile; each rectangle is one stone."""
    L = np.zeros((16, 16), int)
    for n, (x, y, w, h) in enumerate(rs, 1):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                L[yy % 16, xx % 16] = n
    assert (L > 0).all(), "layout leaves a hole"
    return L


def courses(rows):
    """rows: [(height, offset, [widths])] -> rectangles."""
    rs, y = [], 0
    for h, off, ws in rows:
        x = off
        for w in ws:
            rs.append((x, y, w, h))
            x += w
        y += h
    return rects(rs)


def voronoi(seeds):
    L = np.zeros((16, 16), int)
    for y in range(16):
        for x in range(16):
            best, bi = 1e9, 0
            for i, (sx, sy) in enumerate(seeds):
                dx, dy = min(abs(x - sx), 16 - abs(x - sx)), min(abs(y - sy), 16 - abs(y - sy))
                d = dx * dx + dy * dy
                if d < best:
                    best, bi = d, i + 1
            L[y, x] = bi
    return L


# ---------------------------------------------------------------------------------------------------------------------------------- renderer
def render(L, S, tone=None):
    """Label grid to a tone grid (0 darkest .. 6 lightest) and then colours.  Joint pixels are the last row and column of every stone."""
    rng = random.Random(S["seed"])
    pal = K.ramp(S["base"], S.get("shade"), S.get("light"), S.get("k", 1.0) * K.KB)
    body_c = pal[3]
    mr = S.get("mr", .68)
    m = np.clip(body_c * mr, 0, 255)
    pal[0], pal[1] = m * .92, m
    pal[2] = np.clip(body_c * (mr + (1 - mr) * .5), 0, 255)
    ids = sorted(set(L.flatten()))
    body = {i: 3 + rng.choice([-1, 0, 0, 0, 1]) * S.get("var", 1) for i in ids}
    T = np.zeros((16, 16), int)
    hl = S.get("hl", 1)
    for y in range(16):
        for x in range(16):
            i = L[y, x]
            if L[y, (x + 1) % 16] != i or L[(y + 1) % 16, x] != i:
                T[y, x] = 1 if rng.random() > S.get("mnoise", .2) else 2
            elif L[y, (x - 1) % 16] != i or L[(y - 1) % 16, x] != i:
                T[y, x] = min(6, body[i] + hl)
            else:
                T[y, x] = body[i]
    # soft grain: blotches of one tone under and over the body in the stone interiors (two pixel runs)
    g = S.get("grain", .5) / 3.2
    r = np.array([[rng.random() for _ in range(16)] for _ in range(16)])
    r = (r * 2 + np.roll(r, 1, 1) + np.roll(r, 1, 0)) / 4
    flat = np.sort(r.flatten())
    lo, hi = flat[int(256 * g)], flat[int(256 * (1 - g)) - 1]
    for y in range(16):
        for x in range(16):
            if 2 < T[y, x] < 5 and T[y, x] == body[L[y, x]]:
                if r[y, x] <= lo:
                    T[y, x] -= 1
                elif r[y, x] >= hi:
                    T[y, x] += 1
    if tone:
        tone(T, L, S)
    img = np.zeros((16, 16, 3))
    for y in range(16):
        for x in range(16):
            img[y, x] = pal[T[y, x]]
    for (x, y, rows, cols) in S.get("stamps", []):
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch == ".":
                    continue
                img[(y + j) % 16, (x + i) % 16] = pal[int(ch)] if ch in "0123456" else K.h2c(cols[ch])
    for (x, y, c) in S.get("px", []):
        img[y % 16, x % 16] = pal[c] if isinstance(c, int) else K.h2c(c)
    return np.clip(img + .5, 0, 255).astype(np.uint8)


def put(T, x, y, t):
    T[y % 16, x % 16] = t


# ---------------------------------------------------------------------------------------------------------------------------------- the societies
SPEC = {}


def spec(name, layout, **kw):
    SPEC[name] = dict(layout=layout, **kw)


spec("arcanum_court_ashlar", courses([(5, 0, [8, 8]), (6, 0, [16]), (5, 4, [8, 8])]), base="#c8bd9a", shade="#54482c", light="#f6eed2", seed=151, k=1.1, grain=.5,
     stamps=[(2, 6, [".o.", "ooo", ".o."], dict(o="#3fa890")), (10, 6, [".o.", "ooo", ".o."], dict(o="#3fa890")),
             (3, 7, ["6"], {}), (11, 7, ["6"], {})])
spec("bjorn_court_ashlar", voronoi([(2, 3), (9, 1), (14, 6), (6, 8), (11, 12), (1, 13), (7, 14)]), base="#666d78", shade="#242a32", light="#c2cede", seed=152, k=1.0, grain=.35, mnoise=.2,
     px=[(3, 5, "#4a8ad8"), (5, 4, "#4a8ad8"), (7, 5, "#4a8ad8"), (4, 7, "#4a8ad8"), (5, 7, "#4a8ad8"), (6, 7, "#4a8ad8"), (4, 8, "#3a70b8"), (5, 8, "#4a8ad8"), (6, 8, "#3a70b8")])
spec("bloodmaw_court_ashlar", rects([(0, 0, 9, 6), (9, 0, 7, 5), (0, 6, 4, 10), (4, 6, 5, 4), (4, 10, 5, 6), (9, 5, 4, 6), (13, 5, 3, 6), (9, 11, 7, 5)]),
     base="#6a5a4d", shade="#26190f", light="#c8b8a0", seed=153, k=1.1, grain=.8,
     stamps=[(5, 1, ["wWw", ".w."], dict(w="#efe6cf", W="#c4b69a")), (13, 12, ["r", "r", "R"], dict(r="#8a2020", R="#5a1010"))])
spec("dawn_court_ashlar", courses([(8, 0, [8, 8]), (8, 0, [8, 8])]), base="#d0c4a0", shade="#665a3c", light="#fff6dc", seed=154, k=1.0, grain=.6, mr=.74,
     stamps=[(2, 2, [".g.", "ggg", ".g."], dict(g="#e8b83a")), (10, 10, [".g.", "ggg", ".g."], dict(g="#e8b83a")), (3, 3, ["6"], {}), (11, 11, ["6"], {}),
             (11, 1, ["2", ".2", "..2"], {})])


def t_draugr(T, L, S):
    for (x, y) in ((12, 1), (12, 2), (11, 3), (11, 4), (10, 5), (10, 6), (9, 8), (9, 9), (8, 10), (8, 11), (7, 12), (7, 13)):
        put(T, x, y, 1)


spec("draugr_court_ashlar", courses([(8, 0, [10, 6]), (8, 5, [6, 10])]), base="#4c565e", shade="#10161c", light="#aebcc6", seed=155, k=1.2, grain=.6, tone=t_draugr,
     px=[(10, 7, "#8fd0d8")])
spec("frost_court_ashlar", rects([(0, 0, 3, 9), (0, 9, 3, 7), (3, 0, 5, 5), (3, 5, 5, 6), (3, 11, 5, 5), (8, 0, 4, 7), (8, 7, 4, 9), (12, 0, 4, 4), (12, 4, 4, 6), (12, 10, 4, 6)]),
     base="#5a7690", shade="#16263c", light="#e0f2ff", seed=156, k=1.2, grain=.4,
     px=[(4, 6, "#bfe6fa"), (4, 7, "#bfe6fa"), (9, 8, "#bfe6fa"), (9, 9, "#dff2ff")])
spec("gunwarden_court_ashlar", courses([(6, 0, [8, 8]), (3, 0, [16]), (7, 4, [8, 8])]), base="#76695f", shade="#241c16", light="#cabcb0", seed=157, k=1.1, grain=.5,
     stamps=[(0, 6, ["4444444444444444", "3333333333333333", "1111111111111111"], {}), (2, 7, ["o"], dict(o="#d88a3c")), (6, 7, ["o"], dict(o="#d88a3c")),
             (10, 7, ["o"], dict(o="#d88a3c")), (14, 7, ["o"], dict(o="#d88a3c"))])
spec("moonhowl_court_ashlar", None, base="#52587c", shade="#101430", light="#b8c8f0", seed=158, k=1.2, grain=.4,
     stamps=[(2, 2, [".oo..", "oo...", "oo...", "oo...", ".oo.."], dict(o="#c8d4f4")), (3, 3, ["s"], dict(s="#f0f4ff")), (12, 12, ["s"], dict(s="#aebcea")), (13, 5, ["s"], dict(s="#aebcea"))])
spec("strigoi_court_ashlar", courses([(5, 0, [7, 4, 5]), (5, 5, [7, 4, 5]), (6, 2, [7, 4, 5])]), base="#52504a", shade="#12110f", light="#aca89e", seed=159, k=1.1, grain=.6,
     stamps=[(8, 5, ["r", "r", "R"], dict(r="#a02a3a", R="#6a1822")), (2, 10, ["r", "r", "r", "R"], dict(r="#a02a3a", R="#6a1822"))])
spec("thornhide_court_ashlar", courses([(6, 0, [5, 7, 4]), (5, 3, [8, 5, 3]), (5, 0, [4, 6, 6])]), base="#6a5846", shade="#241608", light="#c8ac90", seed=160, k=1.1, grain=.7,
     px=[(1, 0, "#7aa83e"), (2, 0, "#8fbc4a"), (3, 0, "#7aa83e"), (9, 6, "#7aa83e"), (10, 6, "#8fbc4a"), (11, 6, "#7aa83e"), (12, 6, "#6a9034"), (6, 11, "#7aa83e"), (7, 11, "#8fbc4a"),
         (9, 14, "#4a3420"), (10, 13, "#4a3420"), (11, 12, "#4a3420"), (12, 12, "#4a3420"), (13, 11, "#4a3420")])


def cells(kind):
    L = np.zeros((16, 16), int)
    n = 0
    for cy in range(2):
        for cx in range(2):
            if kind == "weave":
                horiz = (cx + cy) % 2 == 0
                parts = [(cx * 8, cy * 8, 8, 4), (cx * 8, cy * 8 + 4, 8, 4)] if horiz else [(cx * 8, cy * 8, 4, 8), (cx * 8 + 4, cy * 8, 4, 8)]
            else:
                parts = [(cx * 8, cy * 8, 8, 8)]
            for (x, y, w, h) in parts:
                n += 1
                L[y:y + h, x:x + w] = n
    return L


spec("vesper_court_ashlar", cells("weave"), base="#6a2234", shade="#1c0610", light="#b0586e", seed=161, k=1.1, grain=.5,
     px=[(7, 3, "#e8c060")])


def pillow(T, L, S):
    """Chamfered corners: the four corner pixels of every 8 x 8 block fall to the joint tone."""
    for by in (0, 8):
        for bx in (0, 8):
            for (dx, dy) in ((0, 0), (6, 0), (0, 6), (6, 6)):
                put(T, bx + dx, by + dy, 2)


SPEC["moonhowl_court_ashlar"]["layout"] = cells("block")
SPEC["moonhowl_court_ashlar"]["tone"] = pillow


def lilin_tile():
    """Fish scales of 8 x 8: two bands, the second shifted by 4; the lower edge of each scale is a lit rim along an arc and the scale beneath sits in its shadow."""
    S = SPEC["lilin_court_ashlar"]
    rng = random.Random(S["seed"])
    pal = K.ramp(S["base"], S["shade"], S["light"], S["k"] * K.KB)
    body = pal[3]
    m = np.clip(body * .68, 0, 255)
    pal[0], pal[1] = m * .92, m
    pal[2] = np.clip(body * .84, 0, 255)
    arc = (4, 5, 6, 7, 7, 6, 5, 4)
    T = np.full((16, 16), 3)
    for k in range(2):
        off = 4 * k
        for y in range(8):
            for x in range(16):
                lx = (x + off) % 8
                a = arc[lx]
                yy = k * 8 + y
                if y == a:
                    T[yy, x] = 5            # lit rim of the scale
                elif y == a + 1 or (y == 0 and a == 7 and False):
                    T[yy, x] = 1            # shadow under the rim
                elif y > a + 1:
                    T[yy, x] = 3 if rng.random() > .3 else 2
    for y in range(16):
        for x in range(16):
            if T[y, x] == 3 and rng.random() < .15:
                T[y, x] = 2 + 2 * rng.randrange(2)
    img = np.zeros((16, 16, 3))
    for y in range(16):
        for x in range(16):
            img[y, x] = pal[T[y, x]]
    for (x, y) in [(2, 2), (3, 1), (3, 2), (3, 3), (4, 3)]:
        pass
    for (x, y, c) in [(5, 1, "#c070f0"), (4, 2, "#c070f0"), (4, 3, "#c070f0"), (5, 4, "#c070f0"), (6, 3, "#e8c0ff")]:
        img[y, x] = K.h2c(c)
    return np.clip(img + .5, 0, 255).astype(np.uint8)


spec("lilin_court_ashlar", None, base="#5a4e7c", shade="#160c2c", light="#c4a8f0", seed=162, k=1.2)


def build(name):
    if name == "lilin_court_ashlar":
        return lilin_tile()
    S = SPEC[name]
    return render(S["layout"], S, S.get("tone"))


def main():
    a = sys.argv[1:]
    out = BLOCK
    if "--out" in a:
        i = a.index("--out")
        out = Path(a[i + 1])
        del a[i:i + 2]
        out.mkdir(parents=True, exist_ok=True)
    for n in a or list(SPEC):
        Image.fromarray(build(n), "RGB").convert("RGBA").save(out / f"{n}.png")
        print("wrote", n)


if __name__ == "__main__":
    main()
