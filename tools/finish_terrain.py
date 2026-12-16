"""Terrain faces of the final block pass: soils, sods, sands, snow, ice, gravel, basalt. See finish_lib.py for the method.

Each builder returns (rgb uint8 16x16x3, emit) where emit is a list of (x, y, (r, g, b), strength) for the glow overlay or [].
Structure is what tells two materials apart (ripples, plates, crumbs, blades, wet clots, strata), never only the colour.
"""
import numpy as np

from finish_lib import (S, colour, despeckle, fnoise, hexrgb, levels, meander, mix, poisson, ramp, rng_for, to_u8, voronoi)

R5 = (-2, -1, 0, 1, 2)


def P(base, k=0.07, steps=R5, warm=0.0):
    return ramp(base, steps, k, warm)


# ------------------------------------------------------------------------------------------------------------------ soils
def soil(name, base, k=0.10, props=(0.14, 0.26, 0.30, 0.20, 0.10), sx=0.7, sy=0.7, crumbs=0, crumb="#ffffff", crumb_k=0.0, despeck=0,
         wet=False, glints=0, glint=None, glint_emit=0):
    """Dirt: clumps of one to three pixels in five close tones, a few crumbs (pebbles) that sit in their own shadow."""
    rng = rng_for(name)
    pal = P(base, k)
    u = mix(rng, [(0.55, 0, 0), (0.3, sx, sy), (0.15, sx * 1.6, sy * 1.6)])
    kk = levels(u, props)
    kk = despeckle(kk, despeck)
    img = colour(kk, pal)
    if wet:  # glossy clots: the lightest pixel of each big lump gets one step lighter
        pass
    for (x, y) in poisson(rng, crumbs, 4.5):
        c = hexrgb(crumb)
        w = int(rng.integers(1, 3))
        for dx in range(w):
            img[y, (x + dx) % S] = c
        sh = pal[0] * 0.9
        img[(y + 1) % S, (x + w - 1) % S] = sh
        img[(y + 1) % S, x] = np.where(w == 1, sh, img[(y + 1) % S, x])
    gl = glint if glint is not None else base
    emit = []
    for (x, y) in poisson(rng, glints, 5.0):
        img[y, x] = ramp(gl, [3], 0.12)[0]
        if glint_emit:
            emit.append((x, y, img[y, x].copy(), glint_emit))
    return to_u8(img), emit


# ------------------------------------------------------------------------------------------------------------------ sods
def blades(name, base, k=0.07, sx=0.55, sy=1.0, props=(0.14, 0.26, 0.30, 0.20, 0.10), despeck=1):
    rng = rng_for(name)
    u = mix(rng, [(0.45, 0, 0), (0.35, sx, sy), (0.2, sx * 2.0, sy * 2.0)])
    kk = despeckle(levels(u, props), despeck) if despeck else levels(u, props)
    return kk, P(base, k)


def sod_top(name, base, k=0.075, style="blades", accent=None, **kw):
    rng = rng_for(name, "top")
    emit = []
    if style == "blades":  # short vertical blades (frost, dusk)
        kk, pal = blades(name, base, k)
    elif style == "moss":  # rounded mounds, lit on the upper left
        u = mix(rng, [(0.4, 0, 0), (0.35, 0.8, 0.8), (0.25, 1.4, 1.4)])
        kk = despeckle(levels(u, (0.16, 0.26, 0.28, 0.20, 0.10)), 1)
        pal = P(base, k)
        up = np.roll(np.roll(kk, 1, 0), 1, 1)
        kk = np.where((up < kk) & (kk < 4), kk + 1, kk)  # lit rim on the upper-left side of a mound
    elif style == "ash":  # dull flat ash, long soft drifts
        u = mix(rng, [(0.35, 0, 0), (0.4, 1.4, 0.8), (0.25, 0.8, 0.8)])
        kk = despeckle(levels(u, (0.2, 0.3, 0.3, 0.15, 0.05)), 2)
        pal = P(base, k)
    elif style == "clot":  # wet clots: fat blobs, a dark crease between them, one wet glint on the biggest
        u = mix(rng, [(0.4, 0, 0), (0.35, 0.8, 0.8), (0.25, 1.4, 1.4)])
        kk = despeckle(levels(u, (0.14, 0.26, 0.30, 0.20, 0.10)), 2)
        pal = P(base, k)
    elif style == "crystal":  # slate-blue turf with a few frosted blades; sparkles are placed, not scattered
        kk, pal = blades(name, base, k, 0.7, 1.1)
    else:
        kk, pal = blades(name, base, k)
    img = colour(kk, pal)
    for kind, n, col, strength in (accent or []):
        pts = poisson(rng, n, 5.2)
        for (x, y) in pts:
            if kind == "fleck":  # a two pixel horizontal fleck
                img[y, x] = hexrgb(col)
                img[y, (x + 1) % S] = hexrgb(col)
            elif kind == "thorn":  # a three pixel stroke with a darker root and a paler tip
                d = 1 if rng.random() < 0.5 else -1
                for i in range(3):
                    img[(y + i) % S, (x + d * i) % S] = ramp(col, [-1, 0, 1][i:i + 1], 0.22)[0] if i < 2 else hexrgb(col)
            elif kind == "ember":  # a glowing pair
                img[y, x] = hexrgb(col)
                emit.append((x, y, hexrgb(col), strength))
            elif kind == "spark":  # a bright pixel with a dim neighbour
                img[y, x] = hexrgb(col)
                emit.append((x, y, hexrgb(col), strength))
                img[y, (x + 1) % S] = P(col, 0.2, (-2,))[0]
            elif kind == "glint":
                img[y, x] = hexrgb(col)
    return to_u8(img), emit


def crack(rng, img, col, emit, strength, length=8, start=None, bias=(1, 0)):
    start = start or (int(rng.integers(0, S)), int(rng.integers(0, S)))
    for (x, y) in meander(rng, start, length, bias, 0.45):
        img[y, x] = hexrgb(col)
        emit.append((x, y, hexrgb(col), strength))


def sod_side(name, top, soil_spec, fringe=(3, 5), style="blades", k=0.075, soil_k=0.10, notch=0.5, lit=1, emit_pts=None, accent=None):
    """The block's side: a ragged fringe of the sod's own tones over its soil. Fringe depth wanders 2..5 px per column (never a regular drip)."""
    rng = rng_for(name, "side")
    t_img, _ = sod_top(name + "_s", top, k, style)
    s_img, _ = soil(name + "_d", soil_spec, soil_k)
    depth = (fnoise(rng, 0.75, 0.75) * (fringe[1] - fringe[0] + 1)).astype(int)[0] + fringe[0]
    # a second smooth row so neighbouring columns differ by at most two
    img = s_img.astype(float).copy()
    for x in range(S):
        d = int(depth[x])
        for y in range(d):
            img[y, x] = t_img[(y + 3) % S, x]
        # the lowest fringe pixel is a darker step of the sod (it sits on the soil)
        if d < S:
            img[d - 1, x] = ramp(img[d - 1, x], [-1], 0.12)[0] if d > 1 else img[d - 1, x]
    if lit:
        for x in range(S):  # the very top row is one step lighter, as vanilla's grass edge
            img[0, x] = ramp(img[0, x], [1], 0.06)[0]
    emit = []
    for kind, n, col, strength in (accent or []):
        for (x, y) in poisson(rng, n, 5.5):
            yy = int(depth[x]) + 2 + int(rng.integers(0, 6))
            if yy < S:
                img[yy % S, x] = hexrgb(col)
                if strength:
                    emit.append((x, yy % S, hexrgb(col), strength))
    return to_u8(img), emit


# ------------------------------------------------------------------------------------------------------------------ sands
def sand(name, base, k=0.045, kind="grain", props=(0.16, 0.34, 0.34, 0.16), plates=0, crumb="#ffffff"):
    """Sand is nearly flat in vanilla (std 9, six tones). Four close tones; the structure is what differs."""
    rng = rng_for(name)
    pal = P(base, k, (-1, 0, 1, 2))
    if kind == "ripple":  # wind ripples: long horizontal bands
        u = mix(rng, [(0.6, 0, 0), (0.3, 1.8, 0.6), (0.1, 1.0, 1.0)])
    elif kind == "grain":
        u = mix(rng, [(0.78, 0, 0), (0.22, 0.9, 0.9)])
    elif kind == "crumb":  # coarse chips
        u = mix(rng, [(0.6, 0, 0), (0.25, 1.2, 1.0), (0.15, 0.7, 0.7)])
    elif kind == "dune":  # clumps
        u = mix(rng, [(0.65, 0, 0), (0.2, 1.0, 1.0), (0.15, 1.5, 1.5)])
    elif kind == "drift":  # soft drifts, a little longer sideways
        u = mix(rng, [(0.65, 0, 0), (0.25, 1.6, 0.8), (0.1, 0.9, 0.9)])
    else:
        u = fnoise(rng, 1.0, 1.0)
    kk = despeckle(levels(u, props), 1, 0.5)
    img = colour(kk, pal)
    if plates:  # salt crust: thin cracks around plates
        cid, d1, d2, pts = voronoi(rng, plates, 3.4)
        edge = (d2 - d1) < 0.9
        img[edge] = ramp(base, [-1], k * 1.2)[0]
    return to_u8(img), []


def snow(name, base, k=0.025, drift=True):
    rng = rng_for(name)
    pal = ramp(base, (-1, 0, 1), k, 0.0)
    u = mix(rng, [(0.3, 0, 0), (0.4, 1.2, 0.9), (0.3, 0.8, 0.8)])
    kk = despeckle(levels(u, (0.16, 0.6, 0.24)), 2)
    return to_u8(colour(kk, pal)), []


def lichen_plates(name, base, hi, k=0.07):
    """Frost lichen: pale rosettes on a dark blue-grey rock (not a lattice: seven cells of unequal size)."""
    rng = rng_for(name)
    cid, d1, d2, pts = voronoi(rng, 7, 3.3)
    pal = P(base, k)
    kk = np.full((S, S), 2)
    for i in range(len(pts)):
        m = cid == i
        r = d1[m].max()
        kk[m & (d1 < r * 0.55)] = 3
        kk[m & (d1 < r * 0.25)] = 4
        kk[m & (d2 - d1 < 0.8)] = 0
    return to_u8(colour(despeckle(kk, 1), pal)), []


# ------------------------------------------------------------------------------------------------------------------ ice
def ice(name, base, k=0.05, cracks=2, style="plain"):
    """Ice: smooth frozen slabs, two long pale fracture lines (not a pattern)."""
    rng = rng_for(name)
    pal = P(base, k, (-2, -1, 0, 1, 2))
    u = mix(rng, [(0.35, 0, 0), (0.35, 0.9, 0.9), (0.3, 1.5, 1.2)])
    kk = despeckle(levels(u, (0.14, 0.28, 0.32, 0.18, 0.08)), 2)
    img = colour(kk, pal)
    for i in range(cracks):
        pts = meander(rng, (int(rng.integers(0, S)), int(rng.integers(0, S))), 7, (1, 0) if i % 2 == 0 else (0, 1), 0.4)
        for (x, y) in pts:
            img[y, x] = pal[4] if style != "dark" else pal[0]
    return to_u8(img), []


# ------------------------------------------------------------------------------------------------------------------ basalt
def basalt_side(name, base, k=0.08):
    """Basalt side (vanilla: vertical columns): streaks one to three pixels wide, a few dark crevices of different length."""
    rng = rng_for(name)
    pal = P(base, k, (-2, -1, 0, 1, 2))
    u = mix(rng, [(0.3, 0, 0), (0.5, 0.55, 3.2), (0.2, 1.2, 1.2)])
    kk = despeckle(levels(u, (0.16, 0.28, 0.30, 0.18, 0.08)), 1)
    img = colour(kk, pal)
    for (x, y) in poisson(rng, 4, 3.6):
        for i in range(int(rng.integers(3, 7))):
            img[(y + i) % S, x] = pal[0]
            if i == 0:
                img[(y - 1) % S, x] = pal[1]
            if rng.random() < 0.5:
                img[(y + i) % S, (x + 1) % S] = pal[1]
    return to_u8(img), []


def basalt_top(name, base, k=0.08):
    """Basalt top: a ring of hexagon-ish columns seen end-on, lit on the upper left."""
    rng = rng_for(name)
    pal = P(base, k, (-2, -1, 0, 1, 2))
    cid, d1, d2, pts = voronoi(rng, 5, 4.4)
    img = np.zeros((S, S, 3))
    ys, xs = np.mgrid[0:S, 0:S]
    for i, (px, py) in enumerate(pts):
        m = cid == i
        t = 1 + int(rng.integers(0, 2)) + 1
        img[m] = pal[t]
        dx = (xs - px + 8) % S - 8
        dy = (ys - py + 8) % S - 8
        lit = m & (dx + dy < -1)
        img[lit] = pal[min(4, t + 1)]
    edge = (d2 - d1) < 1.0
    img[edge] = pal[0]
    return to_u8(img), []


def polished(name, base, k=0.06):
    rng = rng_for(name)
    pal = P(base, k, (-2, -1, 0, 1, 2))
    u = mix(rng, [(0.8, 2.6, 2.0), (0.2, 1.0, 1.0)])
    kk = despeckle(levels(u, (0.1, 0.3, 0.4, 0.15, 0.05)), 2)
    img = colour(kk, pal)
    img[0, :] = pal[3]
    img[:, 0] = pal[3]
    img[S - 1, :] = pal[0]
    img[:, S - 1] = pal[0]
    return to_u8(img), []


# ------------------------------------------------------------------------------------------------------------------ the table
EMBER = ["#c8460c", "#ffb04a"]
SPECS = {}


def reg(name, fn):
    SPECS[name] = fn


# soils
reg("pale_loam", lambda: soil("pale_loam", "#645e56", 0.09, crumbs=3, crumb="#8c867a", sx=1.0, sy=1.0, props=(0.14, 0.24, 0.30, 0.22, 0.10)))
reg("char_loam", lambda: (lambda r: (r[0], r[1]))(_char_loam()))
reg("silver_loam", lambda: soil("silver_loam", "#464d5c", 0.09, glints=3, glint="#8c94a4", glint_emit=150, props=(0.14, 0.26, 0.30, 0.20, 0.10)))
reg("rose_loam", lambda: soil("rose_loam", "#69352a", 0.10, crumbs=2, crumb="#8c4a3a", sx=1.1, sy=0.9))
reg("grave_loam", lambda: soil("grave_loam", "#29221f", 0.12, crumbs=3, crumb="#6a6258"))
reg("charnel_loam", lambda: soil("charnel_loam", "#4b251f", 0.10, crumbs=2, crumb="#7a6a58"))
reg("blood_mud", lambda: soil("blood_mud", "#491719", 0.09, sx=1.7, sy=1.7, props=(0.18, 0.30, 0.30, 0.16, 0.06), despeck=2))
reg("gore_ash", lambda: soil("gore_ash", "#2e2b2b", 0.11, sx=1.3, sy=0.9, props=(0.16, 0.30, 0.30, 0.16, 0.08), despeck=2))


def _char_loam():
    img, _ = soil("char_loam", "#1d1715", 0.12, sx=1.1, sy=1.0)
    img = img.astype(float)
    rng = rng_for("char_loam", "em")
    emit = []
    for (x, y) in poisson(rng, 2, 6.0):
        img[y, x] = hexrgb(EMBER[0])
        emit.append((x, y, hexrgb(EMBER[0]), 170))
        if rng.random() < 0.6:
            img[y, (x + 1) % S] = hexrgb(EMBER[1])
            emit.append(((x + 1) % S, y, hexrgb(EMBER[1]), 254))
    return to_u8(img), emit


# sods
def _pale_sod():
    return sod_top("pale_sod", "#b8b4c8", 0.05, "blades", [("fleck", 1, "#dedbea", 0)])


def _cinder_sod():
    img, emit = sod_top("cinder_sod", "#372923", 0.10, "ash")
    img = img.astype(float)
    rng = rng_for("cinder_sod", "crack")
    crack(rng, img, "#9a3a10", emit, 150, 7, (4, 6))
    # a hotter pixel at the heart of the crack and one lone ember far from it
    x, y, _, _ = emit[3]
    img[y, x] = hexrgb(EMBER[1])
    emit[3] = (x, y, hexrgb(EMBER[1]), 254)
    img[13, 12] = hexrgb(EMBER[0])
    emit.append((12, 13, hexrgb(EMBER[0]), 170))
    return to_u8(img), emit


def _glimmer_sod():
    return sod_top("glimmer_sod", "#58709a", 0.09, "crystal", [("spark", 2, "#b8d4f4", 200)])


def _thorn_sod():
    return sod_top("thorn_sod", "#8a1e34", 0.12, "blades", [("thorn", 2, "#4a0e1c", 0)])


def _gravemoss_sod():
    return sod_top("gravemoss_sod", "#2a3f2f", 0.11, "moss")


def _gore_sod():
    img, e = sod_top("gore_sod", "#982939", 0.075, "clot")
    return img, e


def _dusk_sod_top():
    return sod_top("dusk_sod_top", "#632444", 0.09, "blades")


reg("pale_sod", _pale_sod)
reg("cinder_sod", _cinder_sod)
reg("glimmer_sod", _glimmer_sod)
reg("thorn_sod", _thorn_sod)
reg("gravemoss_sod", _gravemoss_sod)
reg("gore_sod", _gore_sod)
reg("dusk_sod_top", _dusk_sod_top)

reg("pale_sod_side", lambda: sod_side("pale_sod_side", "#b8b4c8", "#645e56", (2, 4), "blades", 0.05, 0.09))
reg("cinder_sod_side", lambda: sod_side("cinder_sod_side", "#372923", "#1d1715", (3, 5), "ash", 0.10, 0.12, accent=[("ember", 1, EMBER[0], 170)]))
reg("glimmer_sod_side", lambda: sod_side("glimmer_sod_side", "#58709a", "#464d5c", (2, 4), "crystal", 0.09, 0.09, accent=[("ember", 1, "#c8e0ff", 200)]))
reg("thorn_sod_side", lambda: sod_side("thorn_sod_side", "#8a1e34", "#69352a", (3, 5), "blades", 0.12, 0.10))
reg("gravemoss_sod_side", lambda: sod_side("gravemoss_sod_side", "#2a3f2f", "#29221f", (3, 5), "moss", 0.11, 0.12))
reg("gore_sod_side", lambda: sod_side("gore_sod_side", "#982939", "#4b251f", (3, 5), "clot", 0.10, 0.10))
reg("dusk_sod_side", lambda: sod_side("dusk_sod_side", "#632444", "#57394a", (2, 4), "blades", 0.09, 0.09))
reg("grave_moss", lambda: sod_top("grave_moss", "#4a5e48", 0.09, "moss"))
reg("mourning_grass", lambda: sod_top("mourning_grass", "#652148", 0.08, "blades"))

# sands
reg("bone_sand", lambda: sand("bone_sand", "#c8c0aa", 0.04, "crumb"))
reg("dune_sand", lambda: sand("dune_sand", "#cc9746", 0.05, "ripple"))
reg("ash_sand", lambda: sand("ash_sand", "#544e4c", 0.07, "drift", (0.18, 0.34, 0.30, 0.18)))
reg("blood_sand", lambda: sand("blood_sand", "#7f1d21", 0.07, "dune", (0.18, 0.34, 0.30, 0.18)))
reg("salt_sand", lambda: sand("salt_sand", "#d6d2cc", 0.035, "grain", plates=4))

# snow, ice
reg("rime_snow_block", lambda: snow("rime_snow_block", "#e7f0f8", 0.03))
reg("frost_lichen", lambda: lichen_plates("frost_lichen", "#5e88a8", "#ffffff", 0.08))
reg("sorrow_ice", lambda: ice("sorrow_ice", "#6f7cbd", 0.06, 1))
reg("packed_sorrow_ice", lambda: ice("packed_sorrow_ice", "#7a88cb", 0.07, 1))

# basalt
reg("ashen_basalt", lambda: basalt_side("ashen_basalt", "#393633", 0.09))
reg("ashen_basalt_top", lambda: basalt_top("ashen_basalt_top", "#494541", 0.07))
reg("polished_ashen_basalt", lambda: polished("polished_ashen_basalt", "#393633", 0.07))
reg("smooth_ashen_basalt", lambda: polished("smooth_ashen_basalt", "#393633", 0.05))
