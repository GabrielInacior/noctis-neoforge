"""Stone, bricks, roof tiles and trims of the final block pass. Vanilla stone is a plain field of 4 to 6 close tones (stone 4, deepslate 5,
andesite 6) and its bricks are big (7 to 8 px) with one soft mortar tone; here every stone gets one structure of its own
(strata, cobbles, plates, pits, veins, glassy sheen, a bone shaft pile) and every brick family its own layout and one calm accent.
"""
import numpy as np

import masonry
from finish_lib import S, colour, despeckle, fnoise, hexrgb, levels, meander, mix, poisson, ramp, rng_for, to_u8, voronoi
from finish_terrain import P

SPECS = {}
EMBER = ["#9a3a10", "#c8460c", "#f47a1e", "#ffb04a"]
RED = ["#98142a", "#d41c34", "#ff4252", "#ff8a8a"]


def reg(name, fn):
    SPECS[name] = fn


# ------------------------------------------------------------------------------------------------------------------ fills
def strata(name, base, k=0.10, sx=2.4, sy=0.6, props=(0.16, 0.26, 0.28, 0.19, 0.11), seams=3):
    """Layered rock: horizontal runs (deepslate), a few dark seams of different length."""
    rng = rng_for(name)
    pal = P(base, k)
    u = mix(rng, [(0.35, 0, 0), (0.45, sx, sy), (0.2, 1.0, 1.0)])
    kk = despeckle(levels(u, props), 1, 0.5)
    img = colour(kk, pal)
    for (x, y) in poisson(rng, seams, 4.2):
        for i in range(int(rng.integers(3, 6))):
            img[y, (x + i) % S] = pal[0]
        img[(y - 1) % S, (x + 1) % S] = pal[3]
    return img


def cobble(name, base, k=0.10, n=9, gap=2.8, sy=1.0):
    """Rounded stones: tone per cell, lit upper left, one dark joint around each."""
    rng = rng_for(name)
    pal = P(base, k)
    cid, d1, d2, pts = voronoi(rng, n, gap, 1.0, sy)
    t = rng.integers(1, 4, size=len(pts))
    img = np.zeros((S, S, 3))
    ys, xs = np.mgrid[0:S, 0:S]
    for i, (px, py) in enumerate(pts):
        m = cid == i
        img[m] = pal[t[i]]
        dx = (xs - px + 8) % S - 8
        dy = (ys - py + 8) % S - 8
        img[m & (dx + dy < -1)] = pal[min(4, t[i] + 1)]
        img[m & (dx + dy > 2)] = pal[max(0, t[i] - 1)]
    img[(d2 - d1) < 0.75] = pal[0]
    return img


def plates(name, base, k=0.09, rows=(3, 4, 3, 3, 3), sx=2.0):
    """Cleft plates: stacked rows of two to four pixels, each cut into long pieces at its own x, per piece tone, a dark step beneath."""
    rng = rng_for(name)
    pal = P(base, k)
    img = np.zeros((S, S, 3))
    y = 0
    for h in rows:
        x = int(rng.integers(0, S))
        pieces = []
        left = S
        while left > 0:
            w = min(left, int(rng.integers(5, 10)))
            pieces.append(w)
            left -= w
        for w in pieces:
            t = int(rng.integers(1, 4))
            for dy in range(h):
                for dx in range(w):
                    tone = t + (1 if dy == 0 else 0) - (1 if dy == h - 1 else 0)
                    img[(y + dy) % S, (x + dx) % S] = pal[int(np.clip(tone, 0, 4))]
            x += w
        y += h
    return img


def pitted(name, base, k=0.09, pits=4):
    """Porous stone: soft blotches and small oval pits, each with a dark top and a lit lower lip."""
    rng = rng_for(name)
    pal = P(base, k)
    u = mix(rng, [(0.4, 0, 0), (0.4, 1.0, 1.0), (0.2, 1.8, 1.8)])
    kk = despeckle(levels(u, (0.16, 0.28, 0.30, 0.18, 0.08)), 1, 0.5)
    img = colour(kk, pal)
    for (x, y) in poisson(rng, pits, 4.5):
        for dx in (0, 1):
            img[y, (x + dx) % S] = pal[0]
            img[(y + 1) % S, (x + dx) % S] = pal[1]
            img[(y + 2) % S, (x + dx) % S] = pal[4]
    return img


def veined(name, base, k, vein, vein_hi=None, n=2, length=11, strength=0, hi_strength=254):
    """Stone with long meandering veins (never a lattice): 1 to 2 per tile; returns emit when the vein glows."""
    rng = rng_for(name)
    pal = P(base, k)
    u = mix(rng, [(0.4, 0, 0), (0.4, 1.0, 1.0), (0.2, 1.8, 1.8)])
    kk = despeckle(levels(u, (0.16, 0.28, 0.30, 0.18, 0.08)), 1, 0.5)
    img = colour(kk, pal)
    emit = []
    v = hexrgb(vein)
    vh = hexrgb(vein_hi or vein)
    for i, (x, y) in enumerate(poisson(rng, n, 7.0)):
        pts = meander(rng, (x, y), length - 3 * i, (1, 0) if i == 0 else (0, 1), 0.35)
        for j, (px, py) in enumerate(pts):
            img[py, px] = v
            if strength:
                emit.append((px, py, v, strength))
        if vein_hi:
            px, py = pts[len(pts) // 2]
            img[py, px] = vh
            if strength:
                emit.append((px, py, vh, hi_strength))
    return img, emit


def glassy(name, base, k=0.07, sheens=2):
    """Polished mineral: three close tones in long soft diagonals and bright sheen strokes on two spots; no grain."""
    rng = rng_for(name)
    pal = P(base, k, (-2, -1, 0, 1, 2))
    a = fnoise(rng, 2.6, 2.6)
    ys, xs = np.mgrid[0:S, 0:S]
    diag = ((xs + ys) % S) / S
    from finish_lib import rank
    u = rank(0.6 * a + 0.4 * np.abs(((xs - ys) % S) / S - 0.5))
    kk = despeckle(levels(u, (0.15, 0.3, 0.3, 0.17, 0.08)), 1, 0.4)
    img = colour(kk, pal)
    for (x, y) in poisson(rng, sheens, 7.0):
        for i in range(4):
            img[(y - i) % S, (x + i) % S] = pal[4]
        img[(y + 1) % S, (x - 1) % S] = pal[3]
    return img


def bone_stack(name, base="#c8bc9c", k=0.06):
    """A pile of long bones: vertical shafts 3 to 5 px wide, lit left edge, dark seam, a knuckle across each shaft at its own height."""
    rng = rng_for(name)
    pal = P(base, k, (-3, -2, -1, 0, 1, 2))
    ws = [6, 5, 5]
    x = int(rng.integers(0, S))
    img = np.zeros((S, S, 3))
    for w in ws:
        knuckle = int(rng.integers(2, 13))
        for dx in range(w):
            xx = (x + dx) % S
            for y in range(S):
                t = 3 if dx == 0 else (1 if dx == w - 1 else 2)
                if dx == w - 1 and w > 3:
                    t = 1
                kn = abs(y - knuckle) <= 1
                img[y, xx] = pal[1] if dx == w - 1 else (pal[4] if dx == 0 else pal[3 if kn else 2])
                if dx == w - 1:
                    img[y, xx] = pal[0] if y % 7 == 0 else pal[1]
        x += w
    return img


# ------------------------------------------------------------------------------------------------------------------ stone fills
reg("abyssal_slate", lambda: to_u8(strata("abyssal_slate", "#16141c", 0.16)))
reg("abyssal_slate_top", lambda: to_u8(strata("abyssal_slate_top", "#16141c", 0.14, 1.4, 1.4)))
reg("cobbled_abyssal_slate", lambda: to_u8(cobble("cobbled_abyssal_slate", "#1f1c27", 0.16, 8)))
reg("catacomb_slate", lambda: to_u8(plates("catacomb_slate", "#474c53", 0.09)))
reg("nightstone", lambda: to_u8(strata("nightstone", "#181824", 0.18, 1.2, 1.2)))
reg("polished_nightstone", lambda: to_u8(glassy("polished_nightstone", "#181824", 0.14, 0)))
reg("spirestone", lambda: to_u8(cobble("spirestone", "#1c1229", 0.16, 6, 3.4)))
reg("rosestone", lambda: to_u8(veined("rosestone", "#94626d", 0.07, "#caa0a6", None, 2, 9)[0]))
reg("saltstone", lambda: to_u8(pitted("saltstone", "#c4c0ba", 0.06, 3)))
reg("ivorite", lambda: to_u8(glassy("ivorite", "#c9c2a7", 0.05, 1)))
reg("gravemire", lambda: to_u8(cobble("gravemire", "#222924", 0.14, 7, 3.2)))
reg("bloodcoral_rock", lambda: to_u8(cobble("bloodcoral_rock", "#8e222c", 0.11, 10, 2.6)))
reg("mirrorstone", lambda: to_u8(glassy("mirrorstone", "#b8c2d4", 0.06, 2)))
reg("bone_mass", lambda: to_u8(bone_stack("bone_mass")))
reg("bone_mass_top", lambda: to_u8(cobble("bone_mass_top", "#a39678", 0.08, 6, 3.4)))


def _hollowstone():
    img = pitted("hollowstone", "#929eac", 0.07, 4)
    rng = rng_for("hollowstone", "spk")
    emit = []
    col = hexrgb("#eaf6ff")
    for (x, y) in poisson(rng, 2, 7.0):
        img[y, x] = col
        emit.append((x, y, col, 220))
        if rng.random() < 0.7:
            img[y, (x + 1) % S] = ramp("#929eac", [2], 0.08)[0]
    return to_u8(img), emit


def _cinderslate():
    img = strata("cinderslate", "#272329", 0.16)
    rng = rng_for("cinderslate", "seam")
    emit = []
    for (x, y, n) in ((3, 6, 6),):
        for i in range(n):
            col = hexrgb(EMBER[2] if i in (1, 2) else EMBER[1])
            img[y, (x + i) % S] = col
            emit.append(((x + i) % S, y, col, 190 if i not in (1, 2) else 254))
            if i == 0:
                img[(y + 1) % S, x] = hexrgb(EMBER[0])
                emit.append((x, (y + 1) % S, hexrgb(EMBER[0]), 150))
    return to_u8(img), emit


def _veinrock():
    img, emit = veined("veinrock", "#38151b", 0.16, RED[1], RED[3], 1, 12, 210, 254)
    return to_u8(img), emit


def _profane():
    img = strata("profane_obsidian", "#1e1228", 0.18, 1.4, 1.4, seams=0)
    rng = rng_for("profane_obsidian", "vein")
    emit = []
    for i, (x, y) in enumerate(((2, 3),)):
        pts = meander(rng, (x, y), 8, (1, 1 if i == 0 else 0), 0.4)
        for j, (px, py) in enumerate(pts):
            col = hexrgb(RED[1] if j % 3 else RED[2])
            img[py, px] = col
            emit.append((px, py, col, 230 if j % 3 else 254))
    return to_u8(img), emit


reg("hollowstone", _hollowstone)
reg("cinderslate", _cinderslate)
reg("veinrock", _veinrock)
reg("profane_obsidian", _profane)


# ------------------------------------------------------------------------------------------------------------------ bricks
LAY = {
    "h": [(4, [0, 5, 11]), (4, [3, 8, 14]), (4, [0, 5, 11]), (4, [3, 8, 14])],
    "i": [(6, [0, 11]), (5, [6]), (5, [2, 10])],
    "j": [(5, [4, 12]), (5, [0, 8]), (6, [4, 12])],
    "k": [(8, [0, 6, 12]), (8, [3, 9, 15])],
    "l": [(3, [0, 8]), (3, [4, 12]), (3, [0, 8]), (3, [4, 12]), (4, [0, 8])],
}


def brick(name, body, mortar, layout, accent=None, chips=0.2, streak="h"):
    lay = LAY.get(layout) or masonry.LAYOUTS[layout]
    return masonry.build_bricks(name, {"body": hexrgb(body), "mortar": hexrgb(mortar)}, lay, accent, chips, streak)


def acc_sheen(img, bricks, body, rng, pal):
    """Glassy bricks: a bright diagonal stroke on two bricks."""
    for b in masonry.pick(bricks, rng, 2, 5):
        ys, xs = b["ys"], b["xs"]
        for i in range(min(3, len(ys) - 1)):
            img[(ys[i + 1]) % S, xs[min(i + 1, len(xs) - 1)] % S] = masonry.tone(pal["body"], 2.2, 6, 0.1, 22)


def acc_moss(img, bricks, body, rng, pal):
    for c in masonry.pick(bricks, rng, 1, 5):
        yy = c["ys"][-1]
        xx0 = c["xs"][int(rng.integers(max(1, len(c["xs"]) - 3)))]
        for i in range(3):
            img[yy % S, (xx0 + i) % S] = hexrgb("#4d6a2c")
        img[(yy - 1) % S, (xx0 + 1) % S] = hexrgb("#6f8f42")


def _brick_emit(name, body, mortar, layout, col_hex, hi_hex, kind):
    """Bricks with a glowing crack: the accent pixels become the emission map."""
    cols = [hexrgb(col_hex), hexrgb(hi_hex)]
    holder = []

    def acc(img, bricks, bodym, rng, pal):
        b = masonry.pick(bricks, rng, 1, 6)[0]
        y, x = b["ys"][1], b["xs"][0]
        pts = [(y, x), (y, x + 1), (y + 1, x + 2), (y + 1, x + 3), (y, x + 4)] if kind == "crack" else [(y, x + i) for i in range(4)]
        for i, (yy, xx) in enumerate(pts):
            col = cols[1] if i == 2 else cols[0]
            img[yy % S, xx % S] = col
            holder.append((xx % S, yy % S, col, 254 if i == 2 else 180))

    img = brick(name, body, mortar, layout, acc)
    return img, holder


reg("catacomb_slate_bricks", lambda: brick("catacomb_slate_bricks", "#474c53", "#26292e", "h"))
reg("cinderslate_bricks", lambda: _brick_emit("cinderslate_bricks", "#2a262c", "#141215", "e", EMBER[1], EMBER[3], "crack"))
reg("hollowstone_bricks", lambda: brick("hollowstone_bricks", "#7e8a99", "#4f5969", "a"))
reg("mirrorstone_bricks", lambda: brick("mirrorstone_bricks", "#b4becf", "#7f889d", "k", acc_sheen))
reg("veinrock_bricks", lambda: _brick_emit("veinrock_bricks", "#3a161c", "#1b090c", "b", RED[1], RED[3], "line"))
reg("rimeslate_bricks", lambda: brick("rimeslate_bricks", "#475e7c", "#27374e", "j"))
reg("spirestone_bricks", lambda: brick("spirestone_bricks", "#2c1d40", "#120a1c", "i"))
reg("rosestone_bricks", lambda: brick("rosestone_bricks", "#a07080", "#6a4450", "l"))
reg("saltstone_bricks", lambda: brick("saltstone_bricks", "#bcb7b0", "#837d78", "g"))
reg("ivorite_bricks", lambda: brick("ivorite_bricks", "#d3ccb0", "#a29a80", "c"))
reg("gravemire_bricks", lambda: brick("gravemire_bricks", "#2f382f", "#141a16", "d", acc_moss))
reg("bloodcoral_rock_bricks", lambda: brick("bloodcoral_rock_bricks", "#9a2a34", "#4a0f15", "f"))
reg("dunesandstone_bricks", lambda: brick("dunesandstone_bricks", "#c99d4c", "#8a6428", "i"))
reg("gloom_bricks", lambda: brick("gloom_bricks", "#43384a", "#221826", "b"))
reg("amber_masonry", lambda: brick("amber_masonry", "#865c42", "#4a2a18", "h"))


# ------------------------------------------------------------------------------------------------------------------ ores
def ore2(name, host, hi, mid, dk, deep=False, want=5):
    """Bold ore: six or seven chunky clusters from masonry.BLOBS, each bevelled (lit on the upper left, shaded on the lower right, a shadow
    pixel under it) on a host stone of streaks in four close tones. The first pass's ore pixels were small and faint next to vanilla's."""
    rng = rng_for(name)
    pal = P(host, 0.07, (-2, -1, 0, 1))
    u = mix(rng, [(0.35, 0, 0), (0.45, 2.2, 0.8), (0.2, 1.0, 1.0)])
    img = colour(despeckle(levels(u, (0.2, 0.3, 0.3, 0.2)), 1, 0.5), pal)
    occupied = np.zeros((S, S), bool)
    placed = 0
    H, M, D = hexrgb(hi), hexrgb(mid), hexrgb(dk)
    for _ in range(9000):
        if placed >= want + 1:
            break
        big = placed < want
        shape = (masonry.BLOBS if big else masonry.SATELLITES)[int(rng.integers(len(masonry.BLOBS) if big else len(masonry.SATELLITES)))]
        if rng.random() < 0.5:
            shape = [r[::-1] for r in shape]
        if rng.random() < 0.4:
            shape = shape[::-1]
        cells = [(y, x) for y, r in enumerate(shape) for x, c in enumerate(r) if c == "#"]
        if big:  # a second lump fused on, so the cluster reads as one chunky vein piece of 11 to 15 px
            sh2 = masonry.BLOBS[int(rng.integers(len(masonry.BLOBS)))]
            oy, ox = ((0, 2), (1, 2), (2, 1), (2, 0))[int(rng.integers(4))]
            cells = sorted(set(cells) | {(y + oy, x + ox) for y, r in enumerate(sh2) for x, c in enumerate(r) if c == "#"})
        y0, x0 = int(rng.integers(S)), int(rng.integers(S))
        pos = [((y0 + y) % S, (x0 + x) % S) for y, x in cells]
        margin = {((py + dy) % S, (px + dx) % S) for py, px in pos for dy in (-1, 0, 1) for dx in (-1, 0, 1)}
        if any(occupied[m] for m in margin):
            continue
        for m in margin:
            occupied[m] = True
        cs = set(pos)
        ys_ = [(py - y0) % S for py, _ in pos]
        xs_ = [(px - x0) % S for _, px in pos]
        dmax = max(a + b for a, b in zip(ys_, xs_)) or 1
        for (py, px), a, b in zip(pos, ys_, xs_):
            t = (a + b) / dmax
            dn, rt = ((py + 1) % S, px) in cs, (py, (px + 1) % S) in cs
            img[py, px] = H if t < 0.28 else (D if (t > 0.8 or (not dn and not rt)) else M)
        for (py, px) in pos:
            if (((py + 1) % S), px) not in cs:
                img[(py + 1) % S, px] = pal[0] * 0.8
        placed += 1
    return to_u8(img)


for _n, _h, _o in (("silver_ore", "#7f7f7f", ("#ffffff", "#b4c0da", "#4a5578")), ("deepslate_silver_ore", "#3d3d43", ("#ffffff", "#b4c0da", "#4a5578")),
                   ("sunstone_ore", "#7f7f7f", ("#fff4a8", "#f0a020", "#8a4410")), ("deepslate_sunstone_ore", "#3d3d43", ("#fff4a8", "#f0a020", "#8a4410"))):
    reg(_n, (lambda n=_n, h=_h, o=_o: ore2(n, h, *o)))
