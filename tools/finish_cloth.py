"""Cloth, rope, quilting, canvas and a few metal/glass furniture faces of the final block pass.

These were 1 px twills and checkerboards (isolated pixel share 0.5 to 0.9, checkerboard 0.2 to 0.4 against vanilla's 0.17 and 0.016).
Vanilla wool is a calm field of three close tones. Here each cloth is a calm field plus ONE woven structure at a readable size
(bands, gingham, chevrons, a 2 px twill, a sack weave, linen slubs, a quilt, a rope twist), so the family differs by structure.
"""
import numpy as np

from finish_lib import S, colour, hexrgb, levels, mix, poisson, ramp, rng_for, to_u8
from finish_terrain import P

SPECS = {}


def field(rng, base, k=0.05, props=(0.25, 0.5, 0.25), sx=1.2):
    pal = P(base, k, (-1, 0, 1))
    u = mix(rng, [(0.35, 0, 0), (0.65, sx, sx)])
    return colour(levels(u, props), pal), pal


def cloth(name, base, thread, kind, k=0.06):
    rng = rng_for(name)
    img, pal = field(rng, base, k)
    base = hexrgb(base)
    th = hexrgb(thread)
    dark = ramp(base, [-2], 0.1)[0]
    ys, xs = np.mgrid[0:S, 0:S]
    if kind == "bands":  # broad horizontal bands, a dark rule and a thread line between them
        for y in range(S):
            r = (y + 3) % 8
            if r == 0:
                img[y] = dark
            elif r == 1:
                img[y] = th
            elif r == 2:
                img[y] = ramp(base, [-1], 0.1)[0]
    elif kind == "vbands":
        for x in range(S):
            r = (x + 2) % 8
            if r == 0:
                img[:, x] = dark
            elif r == 1:
                img[:, x] = th
            elif r == 2:
                img[:, x] = ramp(base, [-1], 0.1)[0]
    elif kind == "gingham":
        a = ((xs // 4 + ys // 4) % 2) == 0
        b = ((xs // 4) % 2 == 0) & ((ys // 4) % 2 == 0)
        c = ramp(base, [1], 0.06)[0]
        d = ramp(th, [0], 0.1)[0]
        img = np.where(a[..., None], c, img)
        img = np.where(b[..., None], ramp(base, [-1], 0.18)[0] * 0.6 + th * 0.4, img)
    elif kind == "chevron":  # rows of zigzag, 2 px wide, in two tones
        up = ((ys // 4) % 2) == 0
        t = np.where(up, ys % 4, 3 - ys % 4)
        stripe = ((xs + t) % 4) < 2
        img = np.where(stripe[..., None], ramp(base, [1], 0.07)[0], ramp(base, [-1], 0.07)[0])
        for y in (3, 11):
            img[y] = th
    elif kind == "felt":
        pass
    elif kind == "twill":  # 2 px diagonal ribs, a dark thread every eighth rib
        rib = ((xs + ys) // 2) % 2 == 0
        img = np.where(rib[..., None], ramp(base, [1], 0.06)[0], ramp(base, [-1], 0.06)[0])
        img = np.where((((xs + ys) % 8) == 0)[..., None], th * 0.9, img)
    elif kind == "sack":  # coarse 2x2 weave, brown thread
        w = ((xs // 2 + ys // 2) % 2) == 0
        img = np.where(w[..., None], ramp(base, [1], 0.08)[0], ramp(base, [-1], 0.08)[0])
        for (x, y) in poisson(rng, 3, 5.0):
            img[y, x] = dark
            img[y, (x + 1) % S] = dark
    elif kind == "linen":
        for y in range(1, S, 3):
            img[y] = ramp(base, [-1], 0.05)[0]
        for (x, y) in poisson(rng, 3, 5.0):
            for i in range(3):
                img[y, (x + i) % S] = ramp(base, [1], 0.06)[0]
    elif kind == "quilt":  # diamond quilting: puffs of 4 px, a stitched seam between them, a button at one crossing
        for y in range(S):
            for x in range(S):
                u = ((x + y) % 8)
                v = ((x - y) % 8)
                seam = u in (0,) or v in (0,)
                if seam:
                    img[y, x] = dark
                else:
                    d = min(u, 8 - u, v, 8 - v)
                    img[y, x] = ramp(base, [1 if d >= 3 else 0], 0.07)[0] if d >= 2 else ramp(base, [0], 0.07)[0]
        img[8, 8] = th
        img[7, 8] = ramp(th, [-1], 0.1)[0]
    elif kind == "pillow":  # one fat cushion: lit centre, dark seam round it, a tuft in the corner
        for y in range(S):
            for x in range(S):
                d = max(abs(x - 7.5), abs(y - 7.5))
                t = 1 if d < 3.2 else (0 if d < 6.2 else -1)
                if d >= 7:
                    img[y, x] = dark
                else:
                    img[y, x] = ramp(base, [t], 0.07)[0]
        img[7:9, 7:9] = th
    elif kind == "canvas":  # plain weave in 2 px blocks (barely there) and panel seams with stitches
        w = ((xs // 2 + ys // 2) % 2) == 0
        img = np.where(w[..., None], ramp(base, [0], 0.04)[0], ramp(base, [-1], 0.05)[0])
        for y in range(S):
            img[y, 0] = dark
            img[y, 8] = dark if y % 2 else ramp(base, [-1], 0.1)[0]
    elif kind == "fringe":  # vertical strands of unequal length, darker tips
        cols = rng.integers(0, 3, size=S)
        for x in range(S):
            for y in range(S):
                img[y, x] = ramp(base, [int(cols[x]) - 1], 0.08)[0]
            ln = int(rng.integers(3, 7))
            for i in range(ln):
                img[S - 1 - i, x] = dark if i < 2 else ramp(base, [int(cols[x]) - 2], 0.08)[0]
        img[0:2] = dark
    elif kind == "rope":  # twisted rope: diagonal strands 5 px wide, a dark gap and a lit edge, period 8
        tone = {0: -2, 1: 1, 2: 1, 3: 0, 4: 0, 5: 0, 6: -1, 7: -1}
        for y in range(S):
            for x in range(S):
                img[y, x] = ramp(base, [tone[(x + y) % 8]], 0.09)[0]
    return to_u8(img)


def plate(name, base, rivet=True, k=0.07, brushed=True):
    """Sheet metal: a bevelled plate, soft horizontal brushing in three tones, a rivet at each corner with its shadow."""
    rng = rng_for(name)
    pal = P(base, k, (-2, -1, 0, 1, 2))
    u = mix(rng, [(0.3, 0, 0), (0.7, 2.6, 0.5)]) if brushed else mix(rng, [(1.0, 1.0, 1.0)])
    img = colour(levels(u, (0.25, 0.5, 0.25)) + 1, pal)
    img[0, :] = pal[3]
    img[:, 0] = pal[3]
    img[S - 1, :] = pal[0]
    img[:, S - 1] = pal[0]
    if rivet:
        for (x, y) in ((2, 2), (13, 2), (2, 13), (13, 13)):
            img[y, x] = pal[4]
            img[y + 1 if y < 8 else y - 1, x + 1 if x < 8 else x - 1] = pal[0] if False else img[y, x] * 0.0 + pal[0]
    return to_u8(img)


def lacquer(name, base, k=0.06):
    rng = rng_for(name)
    pal = P(base, k, (-1, 0, 1, 2))
    u = mix(rng, [(0.5, 0, 0), (0.5, 0.7, 3.0)])
    img = colour(levels(u, (0.3, 0.45, 0.25)) , pal)
    for y in range(S):  # a soft vertical sheen band
        img[y, 4] = pal[2]
        img[y, 5] = pal[3] if y % 5 else pal[2]
        img[y, 6] = pal[2]
    return to_u8(img)


def stained(name, base, k=0.09):
    """Coloured glass in 8 px cells with dark leading, each cell its own tone and a two pixel highlight on the upper left."""
    rng = rng_for(name)
    pal = P(base, k, (-2, -1, 0, 1, 2))
    img = np.zeros((S, S, 3))
    for cy in range(2):
        for cx in range(2):
            t = int(rng.integers(1, 4))
            for y in range(8):
                for x in range(8):
                    img[cy * 8 + y, cx * 8 + x] = pal[t]
            for i in range(2):
                img[cy * 8 + 1 + i, cx * 8 + 1] = pal[4]
            img[cy * 8 + 1, cx * 8 + 2] = pal[4]
    img[0, :] = pal[0]
    img[8, :] = pal[0]
    img[:, 0] = pal[0]
    img[:, 8] = pal[0]
    return to_u8(img)


def carpet(name, base, thread, motif, k=0.05):
    rng = rng_for(name)
    img, pal = field(rng, base, k)
    th = hexrgb(thread)
    dk = ramp(hexrgb(thread), [-1], 0.15)[0]
    ys, xs = np.mgrid[0:S, 0:S]
    d = np.maximum(abs(xs - 7.5), abs(ys - 7.5))
    img[(d >= 6.5) & (d < 7.5)] = th  # inset frame, one pixel
    l1 = abs(xs - 7.5) + abs(ys - 7.5)
    if motif == "lozenge":
        img[(l1 >= 4.5) & (l1 < 5.5)] = dk
        img[(l1 < 1.5)] = th
    elif motif == "cross":
        m = ((abs(xs - 7.5) < 1) & (abs(ys - 7.5) < 4.5)) | ((abs(ys - 7.5) < 1) & (abs(xs - 7.5) < 4.5))
        img[m] = th
    elif motif == "x":
        m = (abs(abs(xs - 7.5) - abs(ys - 7.5)) < 1) & (d < 5)
        img[m] = dk
    elif motif == "star":
        m = (l1 < 1.5) | ((abs(xs - 7.5) < 0.6) & (d < 5)) | ((abs(ys - 7.5) < 0.6) & (d < 5))
        img[m] = th
    elif motif == "dots":
        for (x, y) in ((4, 4), (11, 4), (4, 11), (11, 11), (7, 7), (8, 8), (7, 8), (8, 7)):
            img[y, x] = th
    elif motif == "double":
        img[(d >= 4.5) & (d < 5.5)] = dk
    elif motif == "wave":
        for x in range(2, 14):
            img[int(round(7.5 + 2 * np.sin(x / 2.0))), x] = th
    return to_u8(img)


def reg(name, fn):
    SPECS[name] = fn


for n, b, t, kd in (("salon_vesper_cloth", "#a8283c", "#e3b04b", "bands"), ("salon_thorn_cloth", "#8c1a28", "#c3a35a", "vbands"),
                    ("salon_dawn_cloth", "#e8dcb8", "#c68331", "gingham"), ("salon_frost_cloth", "#445c79", "#eef6ff", "chevron"),
                    ("salon_ashen_cloth", "#837c71", "#d9cfae", "felt"), ("salon_cinder_cloth", "#86421c", "#f47a1c", "twill"),
                    ("salon_penitent_cloth", "#c89a28", "#7a5a18", "sack"), ("salon_pale_cloth", "#9fb7ff", "#d9ddf0", "linen"),
                    ("coffin_pine_lining", "#8f8466", "#6b6048", "quilt"), ("coffin_vesper_lining", "#8a1730", "#f4d57a", "quilt"),
                    ("coffin_strigoi_lining", "#3d5e22", "#638e35", "quilt"), ("coffin_lilin_lining", "#6a2888", "#7e32a0", "quilt"),
                    ("coffin_draugr_lining", "#5e2014", "#7a2214", "quilt"),
                    ("coffin_pine_pillow", "#cfc4a2", "#585c68", "pillow"), ("coffin_vesper_pillow", "#b82444", "#e04868", "pillow"),
                    ("coffin_strigoi_pillow", "#6a9a38", "#94ba55", "pillow"), ("coffin_lilin_pillow", "#a450c8", "#d088f0", "pillow"),
                    ("coffin_draugr_pillow", "#a4361e", "#d05a30", "pillow"),
                    ("dawn_tent_canvas", "#a97a3a", "#724a1c", "canvas"), ("frost_tent_canvas", "#5a82a0", "#294964", "canvas"),
                    ("vesper_tent_canvas", "#9a1d38", "#660d24", "canvas"),
                    ("dawn_tent_fringe", "#a97a3a", "#724a1c", "fringe"), ("frost_tent_fringe", "#5a82a0", "#294964", "fringe"),
                    ("vesper_tent_fringe", "#9a1d38", "#660d24", "fringe"),
                    ("dawn_tent_rope", "#c8a774", "#957853", "rope"), ("frost_tent_rope", "#b8a38a", "#867464", "rope"),
                    ("vesper_tent_rope", "#aa7045", "#7c4e36", "rope"), ("gore_rope", "#66522e", "#47371f", "rope"),
                    ("crypt_rope", "#86703f", "#66522e", "rope")):
    reg(n, (lambda n=n, b=b, t=t, kd=kd: cloth(n, b, t, kd)))

for n, b, t, m in (("salon_vesper_carpet", "#7e1a2c", "#e0b44a", "lozenge"), ("salon_dawn_carpet", "#d8caa0", "#c68331", "cross"),
                   ("salon_thorn_carpet", "#5e1a2a", "#dc2c54", "x"), ("salon_frost_carpet", "#445c79", "#cfe0f0", "star"),
                   ("salon_ashen_carpet", "#45403a", "#cfc5a6", "double"), ("salon_cinder_carpet", "#2c2c32", "#f47a1c", "wave"),
                   ("salon_penitent_carpet", "#b88a20", "#7a4c0a", "double"), ("salon_pale_carpet", "#96acf1", "#e0e8ff", "dots")):
    reg(n, (lambda n=n, b=b, t=t, m=m: carpet(n, b, t, m)))

reg("decor_iron", lambda: plate("decor_iron", "#5c5864", True))
reg("decor_blackiron", lambda: plate("decor_blackiron", "#34313b", False, 0.09, False))
reg("decor_sable", lambda: lacquer("decor_sable", "#342a3a"))
reg("decor_crimson_glass", lambda: (stained("decor_crimson_glass", "#c02a36"), None))  # keeps its glossy _s map
