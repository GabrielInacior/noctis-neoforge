"""Logs of the final block pass: bark, stripped wood and log tops. Each wood has its own bark *structure* (vanilla's oak is vertical
streaks with dark crevices; ours: bone joints, thorn plates, charred blocks with a glowing fissure, drooping grooves, frost scales,
glassy diagonal sheen, a twisted grain, fluted ribs, round knots), so no two are one bark in another colour.
"""
import numpy as np

from finish_lib import S, colour, despeckle, fnoise, hexrgb, levels, meander, mix, poisson, ramp, rng_for, to_u8, voronoi
from finish_terrain import P

SPECS = {}
EMBER = ["#c8460c", "#ffb04a"]


def streaks(rng, sy=3.0, sx=0.55, white=0.25):
    return mix(rng, [(white, 0, 0), (0.55, sx, sy), (0.2, 1.0, 1.0)])


def crevices(rng, img, pal, n=4, lo=3, hi=7, gap=3.4):
    for (x, y) in poisson(rng, n, gap):
        for i in range(int(rng.integers(lo, hi))):
            img[(y + i) % S, x] = pal[0]
        img[(y - 1) % S, x] = pal[1]
        if rng.random() < 0.5:
            img[(y + 1) % S, (x + 1) % S] = pal[1]


def bark(name, base, k=0.09, kind="plain", extra=None, props=(0.16, 0.26, 0.28, 0.19, 0.11)):
    rng = rng_for(name)
    pal = P(base, k)
    emit = []
    if kind == "plain":
        kk = despeckle(levels(streaks(rng), props), 1, 0.5)
        img = colour(kk, pal)
        crevices(rng, img, pal)
    elif kind == "bone":  # pale bone: smooth, with knuckle joints across the log (two, uneven) and a long scar
        u = mix(rng, [(0.3, 0, 0), (0.5, 0.7, 2.4), (0.2, 1.0, 1.0)])
        kk = despeckle(levels(u, (0.12, 0.25, 0.33, 0.20, 0.10)), 1, 0.5)
        img = colour(kk, pal)
        for yy, w in ((9, 1),):
            off = int(rng.integers(0, 3))
            for x in range(S):
                yo = yy + (1 if (x + off) % 7 < 2 else 0)
                img[yo % S, x] = pal[0]
                img[(yo - 1) % S, x] = pal[3] if (x + off) % 5 else pal[2]
        for (x, y) in poisson(rng, 2, 6.0):
            for i in range(4):
                img[(y + i) % S, x] = pal[1]
    elif kind == "thorn":  # dark crimson ridges, two thorn spikes with pale tips
        kk = despeckle(levels(streaks(rng, 3.0, 0.5, 0.2), props), 1, 0.5)
        img = colour(kk, pal)
        crevices(rng, img, pal, 3)
        for (x, y) in poisson(rng, 2, 7.0):
            d = 1 if rng.random() < 0.5 else -1
            img[y, x] = pal[1]
            img[(y - 1) % S, (x + d) % S] = pal[3]
            img[(y - 2) % S, (x + 2 * d) % S] = pal[4]
    elif kind == "char":  # charred blocks: tall rectangular cells, dark crevices, one glowing fissure
        cid, d1, d2, pts = voronoi(rng, 8, 2.9, 1.0, 0.45)
        t = rng.integers(1, 4, size=len(pts))
        img = np.zeros((S, S, 3))
        ys, xs = np.mgrid[0:S, 0:S]
        for i, (px, py) in enumerate(pts):
            m = cid == i
            img[m] = pal[t[i]]
            lit = m & (((xs - px + 8) % S - 8) + ((ys - py + 8) % S - 8) * 0.5 < -0.8)
            img[lit] = pal[min(4, t[i] + 1)]
        img[(d2 - d1) < 0.55] = pal[0]
        start = (int(pts[0][0]), int(pts[0][1]) - 4)
        for (x, y) in meander(rng, start, 6, (0, 1), 0.25):
            img[y, x] = hexrgb(EMBER[0])
            emit.append((x, y, hexrgb(EMBER[0]), 170))
        x, y, _, _ = emit[3]
        img[y, x] = hexrgb(EMBER[1])
        emit[3] = (x, y, hexrgb(EMBER[1]), 254)
    elif kind == "mourn":  # long drooping grooves with a lit lip on the left of each
        u = mix(rng, [(0.15, 0, 0), (0.65, 0.5, 5.0), (0.2, 1.0, 1.6)])
        kk = despeckle(levels(u, (0.2, 0.28, 0.26, 0.16, 0.10)), 1, 0.5)
        img = colour(kk, pal)
        for (x, y) in poisson(rng, 3, 4.5):
            for i in range(int(rng.integers(6, 11))):
                img[(y + i) % S, x] = pal[0]
                img[(y + i) % S, (x - 1) % S] = pal[3] if i % 3 else pal[2]
    elif kind == "scale":  # frost pine plates: offset rows of scale-like plates, lit upper left, frost on the high ones
        cid, d1, d2, pts = voronoi(rng, 9, 2.7, 0.9, 1.3)
        img = np.zeros((S, S, 3))
        t = rng.integers(1, 4, size=len(pts))
        ys, xs = np.mgrid[0:S, 0:S]
        for i, (px, py) in enumerate(pts):
            m = cid == i
            img[m] = pal[t[i]]
            lit = m & (((xs - px + 8) % S - 8) + ((ys - py + 8) % S - 8) < -1.2)
            img[lit] = pal[min(4, t[i] + 1)]
        img[(d2 - d1) < 0.6] = pal[0]
    elif kind == "glass":  # glassy: smooth, three close tones, a diagonal sheen and two dark seams
        a = fnoise(rng, 2.2, 0.8)
        sh = np.roll(a, 3, 1)
        u = mix(rng, [(0.2, 0, 0), (0.5, 1.0, 1.0)]) * 0.0 + 0.7 * np.roll(a, 1, 0) + 0.3 * sh
        from finish_lib import rank
        kk = despeckle(levels(rank(u), (0.2, 0.4, 0.3, 0.1)), 1, 0.4)
        img = colour(kk, pal)
        for i in range(6):  # one short lit diagonal
            img[(3 + i) % S, (4 + i) % S] = pal[4]
        for (x, y) in poisson(rng, 2, 6.0):
            for i in range(5):
                img[(y + i) % S, x] = pal[0]
    elif kind == "twist":  # twisted grain: streaks that lean (one pixel sideways every three rows)
        u = streaks(rng, 3.4, 0.5, 0.25)
        u = np.stack([np.roll(u[y], -(y // 3)) for y in range(S)])
        kk = despeckle(levels(u, props), 1, 0.5)
        img = colour(kk, pal)
    elif kind == "flute":  # fluted: wide ribs lit on the left, dark seam on the right, grain inside
        img = np.zeros((S, S, 3))
        edges = sorted(poisson(rng, 4, 3.2))
        xs0 = sorted(e[0] for e in edges)
        grain = levels(streaks(rng, 3.0, 0.5, 0.4), (0.3, 0.4, 0.3))
        for y in range(S):
            for x in range(S):
                dist = min((x - e) % S for e in xs0)
                nxt = min((e - x) % S for e in xs0)
                base_t = 2
                if dist == 0:
                    base_t = 4
                elif dist == 1:
                    base_t = 3
                if nxt == 0:
                    base_t = 0
                elif nxt == 1:
                    base_t = 1
                if base_t == 2:
                    base_t = 1 + grain[y, x] if grain[y, x] < 2 else 3
                img[y, x] = pal[base_t]
    elif kind == "knot":  # ridges with two round knots
        kk = despeckle(levels(streaks(rng), props), 1, 0.5)
        img = colour(kk, pal)
        for (x, y) in poisson(rng, 2, 6.5):
            for dy, dx, t in ((0, 0, 0), (0, 1, 0), (-1, 0, 2), (-1, 1, 2), (1, 0, 1), (1, 1, 1), (0, -1, 3), (0, 2, 1)):
                img[(y + dy) % S, (x + dx) % S] = pal[t]
    return to_u8(img), emit


def stripped(name, base, k=0.06, kind="plain"):
    """Stripped wood: long smooth grain, three or four close tones; the identity token is small."""
    rng = rng_for(name)
    pal = P(base, k, (-1, 0, 1, 2))
    u = mix(rng, [(0.2, 0, 0), (0.6, 0.5, 4.0), (0.2, 1.0, 1.6)])
    kk = despeckle(levels(u, (0.2, 0.34, 0.30, 0.16)), 1, 0.5)
    img = colour(kk, pal)
    if kind == "bone":
        for yy in (4, 11):
            for x in range(S):
                if (x + yy) % 5:
                    img[yy, x] = pal[0]
    elif kind == "thorn":
        for (x, y) in poisson(rng, 2, 7.0):
            img[y, x] = pal[0]
            img[(y + 1) % S, x] = pal[1]
    elif kind == "char":
        img[:, :] = np.where((np.mgrid[0:S, 0:S][0] > 11)[..., None], ramp(base, [-1], k)[0], img)
    elif kind == "twist":
        u2 = np.stack([np.roll(u[y], -(y // 3)) for y in range(S)])
        img = colour(despeckle(levels(u2, (0.2, 0.34, 0.30, 0.16)), 1, 0.5), pal)
    elif kind == "frost":
        for (x, y) in poisson(rng, 3, 5.0):
            img[y, x] = pal[3]
            img[y, (x + 1) % S] = pal[3]
    elif kind == "glass":
        for i in range(10):
            img[(3 + i) % S, (2 + i) % S] = pal[3]
    elif kind == "mourn":
        for (x, y) in poisson(rng, 3, 5.0):
            for i in range(5):
                img[(y + i) % S, x] = pal[0]
    return to_u8(img), []


def top(name, bark_base, wood_base, k=0.08, shape="thin", pith="dot", off=(0, 0)):
    """Log end as vanilla draws it: a bark border two pixels wide and clean square rings, no noise inside (round rings dither at 16 px).
    What differs between woods: ring widths (thin: 1 px bands, wide: 2 px, mixed), an eccentric heart, and the pith."""
    rng = rng_for(name)
    bp = P(np.asarray(hexrgb(bark_base)) * 0.8, max(k * 1.5, 0.11))
    wp = P(wood_base, max(k * 1.6, 0.12))
    emit = []
    ys, xs = np.mgrid[0:S, 0:S]
    cx, cy = 7.5 + off[0] * 0.5, 7.5 + off[1] * 0.5
    ix = np.abs(xs - cx).astype(int)
    iy = np.abs(ys - cy).astype(int)
    d = np.maximum(ix, iy)
    cheb = np.maximum(np.abs(xs - 7.5).astype(int), np.abs(ys - 7.5).astype(int))
    pats = {"thin": [0, 3, 2, 3, 2, 3, 1, 1], "wide": [0, 3, 3, 2, 2, 3, 3, 1], "mixed": [0, 3, 2, 2, 3, 2, 3, 1]}
    tone = np.array(pats[shape])
    idx = np.clip(d, 0, 7)
    img = wp[tone[idx]].copy()
    bord = cheb >= 6
    bk = levels(mix(rng, [(0.5, 0, 0), (0.5, 1.0, 1.0)]), (0.25, 0.35, 0.25, 0.15))
    bimg = colour(bk, bp)
    bimg = np.where((cheb >= 7)[..., None], colour(np.clip(bk - 1, 0, 4), bp), bimg)
    img = np.where(bord[..., None], bimg, img)
    edge = (cheb == 5) & (xs + ys < 15)
    img = np.where(edge[..., None], wp[3], img)
    core = d < 1
    if pith == "hole":
        img = np.where((d < 2)[..., None] & ~core[..., None], wp[3], img)
        img = np.where(core[..., None], bp[0], img)
    elif pith == "cross":
        img = np.where(core[..., None], wp[0], img)
        for t in (3, 4):
            for (yy, xx) in ((7, 7 - t), (8, 8 + t), (7 - t, 8), (8 + t, 7)):
                img[yy, xx] = wp[1]
    elif pith == "ember":
        img = np.where(core[..., None], hexrgb(EMBER[0]), img)
        for yy in (7, 8):
            for xx in (7, 8):
                emit.append((xx, yy, hexrgb(EMBER[0]), 170))
        img[7, 7] = hexrgb(EMBER[1])
        emit[0] = (7, 7, hexrgb(EMBER[1]), 254)
    elif pith == "drip":  # a weeping crack running down from the heart
        img = np.where(core[..., None], wp[0], img)
        for yy in range(9, 13):
            img[yy, 8] = wp[0] if yy < 12 else wp[1]
    else:
        img = np.where(core[..., None], wp[0], img)
    return to_u8(img), emit


def reg(name, fn):
    SPECS[name] = fn


# bark
reg("bonewood_log", lambda: bark("bonewood_log", "#ada387", 0.07, "bone"))
reg("thornwood_log", lambda: bark("thornwood_log", "#5c2028", 0.12, "thorn"))
reg("cinderwood_log", lambda: bark("cinderwood_log", "#2a2327", 0.14, "char"))
reg("mournwood_log", lambda: bark("mournwood_log", "#2e2038", 0.12, "mourn"))
reg("frostpine_log", lambda: bark("frostpine_log", "#394c61", 0.09, "scale"))
reg("glasswillow_log", lambda: bark("glasswillow_log", "#7f8b98", 0.06, "glass"))
reg("dunecypress_log", lambda: bark("dunecypress_log", "#7a6340", 0.10, "twist"))
reg("rimewood_log", lambda: bark("rimewood_log", "#3d4754", 0.09, "flute"))
reg("sable_log", lambda: bark("sable_log", "#47283a", 0.12, "knot"))
# tops
reg("bonewood_log_top", lambda: top("bonewood_log_top", "#ada387", "#c2b896", 0.07, "wide", "hole"))
reg("thornwood_log_top", lambda: top("thornwood_log_top", "#4a1a20", "#913b39", 0.09, "thin", "cross"))
reg("cinderwood_log_top", lambda: top("cinderwood_log_top", "#2a2327", "#53291a", 0.12, "wide", "ember"))
reg("mournwood_log_top", lambda: top("mournwood_log_top", "#211729", "#4f3f5d", 0.09, "thin", "drip"))
reg("frostpine_log_top", lambda: top("frostpine_log_top", "#29394b", "#99a1ac", 0.07, "mixed", "cross"))
reg("glasswillow_log_top", lambda: top("glasswillow_log_top", "#7f8b98", "#a0aec0", 0.06, "wide", "hole"))
reg("dunecypress_log_top", lambda: top("dunecypress_log_top", "#5f4c30", "#b28a46", 0.08, "thin", "dot", off=(1, 1)))
reg("rimewood_log_top", lambda: top("rimewood_log_top", "#3d4754", "#6f7a87", 0.08, "mixed", "dot"))
reg("sable_log_top", lambda: top("sable_log_top", "#36212e", "#70424c", 0.10, "thin", "dot", off=(-1, 0)))
# stripped
for _n, _b, _k, _kind in (("bonewood", "#c2b896", 0.06, "bone"), ("thornwood", "#913b39", 0.07, "thorn"), ("cinderwood", "#6c3722", 0.07, "char"),
                          ("mournwood", "#4f3f5d", 0.07, "mourn"), ("frostpine", "#99a1ac", 0.06, "frost"), ("glasswillow", "#a0aec0", 0.05, "glass"),
                          ("dunecypress", "#b28a46", 0.06, "twist")):
    reg(f"stripped_{_n}_log", (lambda n=_n, b=_b, k=_k, kd=_kind: stripped(f"stripped_{n}_log", b, k, kd)))
reg("stripped_bonewood_log_top", lambda: top("stripped_bonewood_log_top", "#c2b896", "#dbd2b2", 0.05, "wide", "hole"))
reg("stripped_thornwood_log_top", lambda: top("stripped_thornwood_log_top", "#913b39", "#ad524b", 0.06, "thin", "cross"))
reg("stripped_cinderwood_log_top", lambda: top("stripped_cinderwood_log_top", "#53291a", "#6c3722", 0.07, "wide", "dot"))
reg("stripped_mournwood_log_top", lambda: top("stripped_mournwood_log_top", "#4f3f5d", "#645372", 0.06, "thin", "drip"))
reg("stripped_frostpine_log_top", lambda: top("stripped_frostpine_log_top", "#99a1ac", "#b9c2cc", 0.05, "mixed", "cross"))
reg("stripped_glasswillow_log_top", lambda: top("stripped_glasswillow_log_top", "#a0aec0", "#c0ccda", 0.05, "wide", "hole"))
reg("stripped_dunecypress_log_top", lambda: top("stripped_dunecypress_log_top", "#b28a46", "#cea75e", 0.06, "thin", "dot", off=(1, 1)))
