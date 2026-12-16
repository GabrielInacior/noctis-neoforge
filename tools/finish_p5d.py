"""Block pass 5, part 4: cloth, awnings, hall bindings and parchments, coffin boards and linings, unlit lamp glass (see finish_p5.py).

The eight salon awnings were vertical stripes in eight colour sets, the four hall bindings one leather band, the four parchments one
page of text: recolours. Here each faction has its own stripe rhythm (unequal widths, never a lattice) and its own hem, its own
binding (studs, braid, fur, runes) and its own page (a staff with notes, a wax seal, runes, knotwork).
"""
import numpy as np

from finish_lib import S, hexrgb, rng_for, to_u8
from finish_p5 import farthest, planks5, tidy
from finish_p5b import mottle, rstep

SPECS = {}


def reg(name, fn):
    SPECS[name] = fn


# ------------------------------------------------------------------------------------------------------------------ awnings
def hem_depth(kind, rng):
    if kind == "scallop":
        d = []
        for w, h in ((5, 3), (4, 2), (4, 3), (3, 2)):
            d += [max(1, int(round(h * (1 - (abs(i - (w - 1) / 2) / (w / 2 + 0.3)) ** 2)))) for i in range(w)]
        return d
    if kind == "point":
        d = []
        for w, h in ((5, 4), (3, 2), (5, 4), (3, 3)):
            d += [max(1, int(round(h * (1 - abs(i - (w - 1) / 2) / (w / 2 + 0.3))))) for i in range(w)]
        return d
    if kind == "zig":
        pat = [1, 2, 3, 4, 3, 2, 1, 2, 3, 2, 1, 2, 3, 4, 3, 2]
        return pat
    if kind == "tassel":
        return [1, 1, 3, 1, 1, 2, 1, 4, 1, 1, 2, 1, 3, 1, 1, 2]
    if kind == "ragged":
        return [2, 3, 1, 3, 4, 2, 1, 2, 3, 3, 1, 2, 4, 3, 2, 1]
    if kind == "leaf":
        d = []
        for w, h in ((4, 4), (4, 3), (3, 4), (5, 3)):
            d += [max(1, int(round(h * (1 - abs(i - (w - 1) / 2) / (w / 2 + 0.2))))) for i in range(w)]
        return d
    return [1] * S  # plain


def awning(name, stripes, hem, trim=None):
    """stripes: [(width, '#hex'), ...] widths sum to 16; hem kind; trim = '#hex' of the band above the hem."""
    rng = rng_for(name)
    assert sum(w for w, _ in stripes) == S, (name, stripes)
    img = np.zeros((S, S, 3))
    x = 0
    cols = []
    first = hexrgb(stripes[0][1])
    for w, hx in stripes:
        pal = rstep(first * 0.3 + hexrgb(hx) * 0.7, 8.0)
        for i in range(w):
            col = {"pal": pal}
            cols.append((pal, i, w))
        x += w
    depth = hem_depth(hem, rng)
    d0 = 12
    tpal = rstep(trim, 8.0) if trim else None
    for x in range(S):
        pal, i, w = cols[x]
        for y in range(S):
            v = 3
            if w >= 3 and i == 0:
                v += 1
            if w >= 2 and i == w - 1:
                v -= 1
            if y < 2:
                v -= 1  # shadow under the frame
            if y >= 6 and y < 9 and x % 1 == 0 and (i == 0 and w >= 3):
                v += 0
            if y == d0 - 1 and trim:
                img[y, x] = tpal[4]
                continue
            if y == d0 and trim:
                img[y, x] = tpal[2]
                continue
            if y >= d0 + (1 if trim else 0):
                k = y - (d0 + (1 if trim else 0))
                if k < depth[x]:
                    img[y, x] = pal[int(np.clip(v - (1 if k == depth[x] - 1 else 0), 0, 6))]
                else:
                    img[y, x] = pal[0] * 0.55
                continue
            img[y, x] = pal[int(np.clip(v, 0, 6))]
    return to_u8(img)


AWN = {
    "vesper": ([(5, "#9a2335"), (1, "#1c0f19"), (3, "#9a2335"), (2, "#c2666f"), (1, "#1c0f19"), (4, "#9a2335")], "scallop", "#1c0f19"),
    "dawn": ([(4, "#f0e8d4"), (2, "#d7a667"), (5, "#f0e8d4"), (1, "#d7a667"), (4, "#f0e8d4")], "point", "#c4903c"),
    "frost": ([(3, "#e4ddcb"), (3, "#a19b90"), (2, "#67462d"), (5, "#e4ddcb"), (3, "#a19b90")], "ragged", None),
    "pale": ([(6, "#b1b7c1"), (2, "#6b7486"), (4, "#d8e0f8"), (1, "#6b7486"), (3, "#b1b7c1")], "tassel", "#6b7486"),
    "penitent": ([(2, "#e9bf5b"), (2, "#a67c1c"), (2, "#e9bf5b"), (2, "#a67c1c"), (8, "#e9bf5b")], "plain", "#a67c1c"),
    "cinder": ([(4, "#86421c"), (2, "#19171d"), (6, "#86421c"), (4, "#aa7859")], "zig", "#19171d"),
    "ashen": ([(7, "#918a7f"), (1, "#4a4541"), (3, "#d5c8ac"), (5, "#918a7f")], "ragged", None),
    "thorn": ([(3, "#cc274d"), (4, "#e66980"), (2, "#321525"), (3, "#cc274d"), (4, "#e66980")], "leaf", "#321525"),
}
for _f, (_st, _h, _t) in AWN.items():
    reg(f"salon_{_f}_awning", (lambda n=f"salon_{_f}_awning", st=_st, h=_h, t=_t: awning(n, st, h, t)))


# ------------------------------------------------------------------------------------------------------------------ hall bindings
def binding(f):
    n = f + "_hall_binding"
    rng = rng_for(n)
    if f == "vesper":
        L, G = rstep("#662d3a", 8.0), rstep("#c07b49", 9.0)
        rows = [(G, 4), (G, 3), (L, 3), (L, 4), (L, 3), (L, 3), (L, 4), (L, 3), (L, 3), (L, 2), (G, 3), (G, 4), (L, 2), (L, 3), (L, 2), (L, 1)]
        img = np.array([[rows[y][0][rows[y][1]] for _ in range(S)] for y in range(S)], float)
        for (x, y) in ((2, 3), (7, 4), (13, 3), (4, 8), (10, 8), (15, 8)):
            img[y, x], img[y + 1, x] = G[5], G[2]
        return to_u8(img)
    if f == "dawn":
        L, G = rstep("#775536", 8.0), rstep("#d9a850", 9.0)
        img = np.array([[L[3 + (1 if y in (0, 5, 10) else 0) - (1 if y in (4, 9, 15) else 0)] for _ in range(S)] for y in range(S)], float)
        for y in range(6, 9):  # braided cord: a diagonal twist of 3 px, 5 px pitch
            for x in range(S):
                img[y, x] = G[4] if ((x + y * 2) % 5) < 3 else G[2]
        for x in range(S):
            img[5, x], img[9, x] = G[1], G[1]
        for y in (1, 2, 12, 13):
            for x in (2, 8, 14):
                img[y, x] = G[4] if y in (1, 12) else G[2]
        return to_u8(img)
    if f == "frost":
        L, F = rstep("#5a5351", 8.0), rstep("#d8d0c0", 9.0)
        img = np.array([[L[3 + (1 if y in (6, 11) else 0) - (1 if y in (10, 15) else 0)] for _ in range(S)] for y in range(S)], float)
        depth = [5, 6, 4, 6, 7, 5, 4, 6, 5, 7, 6, 4, 5, 6, 7, 5]
        for x in range(S):
            for y in range(depth[x]):
                img[y, x] = F[3 + (1 if y < depth[x] - 2 else -1) + (1 if (x + y) % 4 == 0 else 0)]
        for (x, y) in ((3, 12), (9, 13), (13, 12)):
            img[y, x] = F[5]
        return to_u8(img)
    # bjorn: dark leather with a band of carved runes in brass
    L, G = rstep("#4c4038", 8.0), rstep("#b18e54", 9.0)
    img = np.array([[L[3 + (1 if y in (0, 4, 11) else 0) - (1 if y in (3, 10, 15) else 0)] for _ in range(S)] for y in range(S)], float)
    glyphs = [[(0, 0), (0, 1), (0, 2), (0, 3), (1, 1), (2, 0)], [(0, 0), (1, 1), (2, 2), (2, 0), (0, 2), (1, 3)], [(1, 0), (1, 1), (1, 2), (1, 3), (0, 1), (2, 2)]]
    xs = [1, 6, 10]
    for gi, gx in enumerate(xs):
        for (dx, dy) in glyphs[gi]:
            img[5 + dy, gx + dx] = G[4]
    for x in (3, 8, 13):
        img[13, x] = G[3]
    return to_u8(img)


for _f in ("vesper", "dawn", "frost", "bjorn"):
    reg(f"{_f}_hall_binding", (lambda f=_f: binding(f)))


# ------------------------------------------------------------------------------------------------------------------ parchments
def parchment(f):
    n = f + "_hall_parchment"
    rng = rng_for(n)
    base = {"vesper": "#c0a080", "dawn": "#ccb081", "frost": "#c3ac82", "bjorn": "#bda97f"}[f]
    img = np.array(mottle(n + "_p", base, 4.0, n_stones=0), float)
    ink = rstep("#6a4c3a" if f != "frost" else "#4a6280", 12.0)
    pal = rstep(base, 4.0)
    for i in range(S):  # a slightly darker rim on the lower right
        img[S - 1, i] = pal[1]
        img[i, S - 1] = pal[1]
        img[0, i] = pal[4]
        img[i, 0] = pal[4]
    if f == "vesper":  # a staff of five lines with notes
        for y in (3, 5, 7, 9, 11):
            for x in range(2, 14):
                img[y, x] = ink[2]
        for (x, y) in ((3, 8), (6, 5), (9, 7), (12, 4)):
            img[y, x] = img[y, x + 1] = ink[0]
            img[y - 1, x + 1] = img[y - 2, x + 1] = ink[0]
    elif f == "dawn":  # text and a wax seal
        for y, ln in ((3, 10), (5, 8), (7, 11), (9, 6)):
            x = 2
            while x < 2 + ln:
                w = int(rng.integers(2, 4))
                for i in range(w):
                    img[y, x + i] = ink[2]
                x += w + 1
        for (dx, dy, v) in ((0, 0, 2), (1, 0, 3), (2, 0, 2), (0, 1, 3), (1, 1, 4), (2, 1, 3), (0, 2, 1), (1, 2, 2), (2, 2, 1)):
            img[11 + dy, 10 + dx] = rstep("#a01c26", 10.0)[v]
    elif f == "frost":  # runes: tall strokes with one branch
        for gx in (2, 5, 8, 11):
            top = int(rng.integers(3, 6))
            for y in range(top, top + 5):
                img[y, gx] = ink[2]
            img[top + 1, gx + 1] = ink[2]
            img[top + 2, gx + 2 if gx < 11 else gx - 1] = ink[2]
        for x in range(2, 14):
            img[11, x] = ink[2] if x % 4 else img[11, x]
    else:  # bjorn: a knotted border and two lines
        for x in range(1, 15):
            img[2, x] = ink[2] if x % 4 < 2 else ink[1]
            img[13, x] = ink[2] if (x + 2) % 4 < 2 else ink[1]
        for y, ln in ((5, 9), (8, 6)):
            x = 3
            while x < 3 + ln:
                w = int(rng.integers(2, 4))
                for i in range(w):
                    img[y, x + i] = ink[2]
                x += w + 1
    return to_u8(img)


for _f in ("vesper", "dawn", "frost", "bjorn"):
    reg(f"{_f}_hall_parchment", (lambda f=_f: parchment(f)))


# ------------------------------------------------------------------------------------------------------------------ coffin boards
def vplanks(name, base, widths, joints, k=0.075, warm=0.0, knots=0, grain=3):
    img = planks5(name, base, widths, joints, grain=grain, k=k, warm=warm, knots=knots)
    return to_u8(np.rot90(img, 1).copy())


reg("coffin_pine_plank", lambda: vplanks("coffin_pine_plank", "#795933", (5, 4, 3, 4), (4, 11, 7, 2), 0.08, knots=1))
reg("coffin_vesper_plank", lambda: vplanks("coffin_vesper_plank", "#3a2030", (4, 4, 4, 4), (6, 12, 3, 9), 0.2))
reg("coffin_strigoi_plank", lambda: vplanks("coffin_strigoi_plank", "#3c5a28", (3, 5, 4, 4), (9, 3, 12, 6), 0.1))
reg("coffin_lilin_plank", lambda: vplanks("coffin_lilin_plank", "#5a32a0", (6, 3, 4, 3), (5, 10, 2, 12), 0.1))
reg("coffin_draugr_plank", lambda: vplanks("coffin_draugr_plank", "#a89f86", (4, 5, 3, 4), (8, 2, 11, 5), 0.07, warm=0.4))


def quilt(name, base, pitch, step=7.0, buttons=True):
    """Padded lining: soft pillows of unequal size, a lit upper left, a crease between, a button at some of the crossings."""
    rng = rng_for(name)
    pal = rstep(base, step)
    cuts = [0, pitch[0], pitch[0] + pitch[1], S]
    L = np.zeros((S, S), int)
    ys, xs = np.mgrid[0:S, 0:S]
    for y in range(S):
        for x in range(S):
            gx = max(i for i in range(3) if x >= cuts[i])
            gy = max(i for i in range(3) if y >= cuts[i])
            w = cuts[gx + 1] - cuts[gx]
            h = cuts[gy + 1] - cuts[gy]
            dx, dy = x - cuts[gx], y - cuts[gy]
            v = 3
            if dx == w - 1 or dy == h - 1:
                v = 1
            elif dx == 0 or dy == 0:
                v = 4
            elif dx + dy >= w + h - 6:
                v = 2
            elif dx + dy <= 3:
                v = 4
            L[y, x] = v
    img = pal[L]
    for cx in cuts[:2]:
        for cy in cuts[:2]:
            if buttons and (cx + cy) % 2 == 0:
                img[(cy) % S, (cx) % S] = pal[5]
                img[(cy + 1) % S, (cx + 1) % S] = pal[0]
    return to_u8(img)


reg("coffin_pine_lining", lambda: quilt("coffin_pine_lining", "#8f8466", (7, 5), 7.0))
reg("coffin_vesper_lining", lambda: quilt("coffin_vesper_lining", "#8a1730", (5, 6), 9.0))
reg("coffin_strigoi_lining", lambda: quilt("coffin_strigoi_lining", "#3d5e22", (6, 4), 7.0))
reg("coffin_lilin_lining", lambda: quilt("coffin_lilin_lining", "#6a2888", (4, 7), 9.0))
reg("coffin_draugr_lining", lambda: quilt("coffin_draugr_lining", "#5e2014", (6, 6), 7.0))
reg("oxblood_velvet", lambda: quilt("oxblood_velvet", "#7e1a2c", (7, 5), 8.0))


# ------------------------------------------------------------------------------------------------------------------ cloth
def twill(name, a, b, widths, step=7.0):
    """Two-tone twill: diagonal rib of unequal runs (a fabric weave, not a checker)."""
    pa, pb = rstep(a, step), rstep(b, step)
    img = np.zeros((S, S, 3))
    edges = np.cumsum([0] + list(widths))
    for y in range(S):
        for x in range(S):
            d = (x - y) % S
            bi = int(np.searchsorted(edges, d, side="right") - 1)
            pal = pa if bi % 2 == 0 else pb
            v = 3 + (1 if d == edges[bi] else 0) - (1 if d == edges[bi + 1] - 1 and widths[bi] > 2 else 0)
            img[y, x] = pal[v]
    return to_u8(img)


reg("salon_penitent_cloth", lambda: twill("salon_penitent_cloth", "#bc8f20", "#a67c1c", (3, 2, 4, 1, 3, 3)))


def canvas(name, base, step=6.0):
    """Tent canvas: broad panels with a seam of its own width and a stitched hem line; folds lit on the left of each panel."""
    rng = rng_for(name)
    pal = rstep(base, step)
    seams = [0, 5, 11]
    img = np.zeros((S, S, 3))
    for y in range(S):
        for x in range(S):
            gx = max(i for i in range(3) if x >= seams[i])
            dx = x - seams[gx]
            w = (seams + [S])[gx + 1] - seams[gx]
            v = 3 + (1 if dx == 1 else 0) - (1 if dx == w - 1 else 0)
            if dx == 0:
                v = 1
            if y in (3, 11) and dx in (2, 3, 6, 7):
                v = 2
            img[y, x] = pal[v]
    return to_u8(img)


reg("frost_tent_canvas", lambda: canvas("frost_tent_canvas", "#537c9a"))


# ------------------------------------------------------------------------------------------------------------------ unlit lamp glass
GLASS = {"pale": "#3a3e4c", "penitent": "#40382a", "cinder": "#3e302a", "thorn": "#3a2c38", "frost": "#34444e", "vesper": "#453025", "ashen": "#3e3a36", "dawn": "#453e2f"}
FRAME = {"pale": "cross", "penitent": "rows", "cinder": "diamond", "thorn": "cols", "frost": "single", "vesper": "cross2", "ashen": "rows2", "dawn": "diag"}


def glass_off(f):
    n = f"salon_{f}_glass_off"
    rng = rng_for(n)
    pal = rstep(GLASS[f], 7.0)
    kind = FRAME[f]
    img = np.zeros((S, S, 3))
    for y in range(S):
        for x in range(S):
            v = 3
            # soft diagonal sheen across the pane
            d = (x + y) % S
            if 3 <= d <= 5:
                v = 4
            elif 6 <= d <= 7:
                v = 3
            elif d >= 12:
                v = 2
            img[y, x] = pal[v]
    bar = pal[1]
    barhi = pal[4]

    def hbar(y):
        for x in range(S):
            img[y, x] = bar
            img[(y - 1) % S, x] = barhi if (y - 1) % S not in (0,) else img[(y - 1) % S, x]

    def vbar(x):
        for y in range(S):
            img[y, x] = bar
            img[y, (x - 1) % S] = barhi

    for i in range(S):
        img[0, i], img[S - 1, i], img[i, 0], img[i, S - 1] = bar, bar, bar, bar
    if kind in ("cross", "cross2"):
        hbar(8 if kind == "cross" else 6)
        vbar(8 if kind == "cross" else 10)
    elif kind in ("rows", "rows2"):
        for y in ((5, 10) if kind == "rows" else (7,)):
            hbar(y)
    elif kind == "cols":
        vbar(5)
        vbar(11)
    elif kind == "diamond":
        for i in range(1, S - 1):
            img[i, i] = bar
            img[i, S - 1 - i] = bar
    elif kind == "diag":
        for i in range(1, S - 1):
            img[i, i] = bar
        hbar(11)
    return to_u8(img)


for _f in GLASS:
    reg(f"salon_{_f}_glass_off", (lambda f=_f: glass_off(f)))
