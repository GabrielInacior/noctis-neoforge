"""Block pass 7 (epic 2, 17/12/2026): ground that does not read as wallpaper.

Review of the pass-6 sheets: the Limiar and Gehena ground showed a lattice of blobs in a 6x6 wall (the accent clusters were spread with a
farthest-point rule, which is a grid by construction, and the soft 2 px noise made blobs 4 to 6 px wide at a strong contrast). Vanilla
grass, gravel, sand and dirt are the opposite: almost all of the variation is at the pixel scale, the large scale is a faint drift.
So here a ground face is one level field whose power is mostly at 0.5 px and 1.1 px (together 80 percent of the weight) and only 18 percent
at 3 px (a patch drift), ranked and cut into 6 tones one small luminance step apart; there are no accent clusters at all except the
ember and glint pixels that carry a glow map. Turf sides take their cap from the same grain and their fringe depths from a random
walk, so the fringe has no period. Deterministic (CRC32 of the name) and toroidal, so tiles match.
"""
import numpy as np

from finish_lib import S, hexrgb, levels, rank, fnoise, rng_for, to_u8
from finish_p5 import EMBER, ember_spots, ember_px
from finish_p5b import rstep

SPECS = {}


def reg(name, fn):
    SPECS[name] = fn


def field(name, base, step=6.0, props=(0.10, 0.19, 0.26, 0.24, 0.14, 0.07), w=(0.70, 0.22, 0.08), s=(0.42, 0.95, 3.0), warm=0.0, lo=1, salt=""):
    rng = rng_for(name, "p7" + salt)
    u = rank(sum(wi * fnoise(rng, si) for wi, si in zip(w, s)))
    L = np.clip(levels(u, props) + lo, 0, 6)
    return np.array(rstep(base, step, warm))[L]


def hot(img, name, n=2, cols=EMBER, brighter=lambda c: c.sum() > 0):
    rng = rng_for(name, "emit7")
    lum = img.sum(2)
    cand = [(x, y) for y in range(S) for x in range(S) if lum[y, x] <= np.quantile(lum, 0.45)]
    return ember_px(img, ember_spots(rng, cand, n), cols)


GLIM = ["#2a3c5e", "#6f8fc0", "#b8d4f4", "#e0eeff"]


def ground(name, base, step, emit=None, cols=EMBER, n=2, **kw):
    def build():
        img = field(name, base, step, **kw)
        if emit:
            e = hot(img, name, n, cols)
            return to_u8(img), e
        return to_u8(img)
    reg(name, build)


# soils, gravel and sand (hex = the mean of the pass 6 face, so the colour meaning is unchanged)
ground("gloam_loam", "#5b4c5e", 5.5, warm=0.3)
ground("silver_loam", "#5b6375", 5.5)
ground("pale_loam", "#7c7568", 6.0)
ground("rose_loam", "#6b372c", 5.5)
ground("grave_loam", "#2d2723", 4.5)
ground("charnel_loam", "#4e2922", 5.0)
ground("blood_mud", "#5f2122", 5.0, warm=0.3, w=(0.64, 0.26, 0.10), s=(0.5, 1.0, 3.0))   # mud is smoother: a wet sheen, still no blobs
ground("gravemire", "#3f4e42", 5.5)
ground("char_loam", "#3d3836", 7.0, emit=True, n=1)
ground("ember_gravel", "#393230", 8.0, emit=True, n=2, w=(0.68, 0.24, 0.08), s=(0.42, 0.9, 2.6))
ground("pale_gravel", "#888fa6", 7.5, w=(0.68, 0.24, 0.08), s=(0.42, 0.9, 2.6), props=(0.14, 0.22, 0.26, 0.20, 0.12, 0.06))
ground("mirror_sand", "#c3cadd", 3.6, props=(0.10, 0.22, 0.30, 0.22, 0.12, 0.04), w=(0.5, 0.3, 0.2))
# turf, sod, duff, peat tops
ground("twilight_sod_top", "#4b8674", 6.0)
ground("silver_turf_top", "#92a8a2", 5.0)
ground("heather_turf_top", "#7f6ba6", 6.0)
ground("glimmer_sod", "#5c749f", 6.5, emit=True, n=2, cols=GLIM)
ground("silverwood_duff_top", "#356169", 5.5)
ground("gloam_peat_top", "#2c3143", 4.5)
ground("gore_sod", "#982939", 5.5, props=(0.12, 0.22, 0.28, 0.22, 0.11, 0.05))
ground("pale_sod", "#b7b3c7", 4.5)
ground("thorn_sod", "#8b2036", 6.0)
ground("gravemoss_sod", "#2f4534", 5.0)
ground("dusk_sod_top", "#642545", 5.0)
ground("cinder_sod", "#503f39", 8.0, emit=True, n=1)


# ------------------------------------------------------------------------------------------------------------------ sides
def fringe(name, n=S, lo=1, hi=6):
    """Cap depth per column: a bounded random walk with no period (a ragged, hand-torn edge, never 1-2-3-1-2-3)."""
    rng = rng_for(name, "fringe")
    for _ in range(200):
        d, v = [], int(rng.integers(lo + 1, hi))
        for _ in range(n):
            v = int(np.clip(v + rng.choice([-2, -1, -1, 0, 1, 1, 2]), lo, hi))
            d.append(v)
        d = np.array(d)
        if abs(d[0] - d[-1]) <= 1 and d.std() >= 1.1 and all(abs(np.corrcoef(d, np.roll(d, k))[0, 1]) < 0.55 for k in (3, 4, 5, 6, 8)):
            return d
    return d


def side(name, top_name, soil_name, lo=1, hi=5, glow=None, capk=1.0):
    def build():
        t = SPECS[top_name]()
        top = np.array(t[0] if isinstance(t, tuple) else t, float)
        e = t[1] if isinstance(t, tuple) else []
        so = SPECS[soil_name]()
        img = np.array(so[0] if isinstance(so, tuple) else so, float)
        d = fringe(name, lo=lo, hi=hi)
        emit = []
        for x in range(S):
            for y in range(d[x]):
                img[y, x] = top[(y + 5) % S, x] * capk
            img[d[x] % S, x] = img[d[x] % S, x] * 0.9 + top[(d[x] + 5) % S, x] * 0.1
            img[(d[x] - 1) % S, x] *= 0.86
        # a glow pixel of the top grain that falls in the cap keeps its place and strength
        for (x, y, c, a) in e:
            yy = (y - 5) % S
            if yy < d[x]:
                emit.append((x, yy, c, a))
        if glow and not emit:
            rng = rng_for(name, "emit7")
            cand = [(x, y) for x in range(S) for y in range(d[x] - 1) if d[x] >= 3]
            x, y = cand[int(rng.integers(len(cand)))]
            emit = ember_px(img, [(x, y)], glow)
        return (to_u8(img), emit) if emit else to_u8(img)
    reg(name, build)


side("twilight_sod_side", "twilight_sod_top", "gloam_loam")
side("silver_turf_side", "silver_turf_top", "gloam_loam")
side("heather_turf_side", "heather_turf_top", "gloam_loam", hi=6)
side("silverwood_duff_side", "silverwood_duff_top", "grave_loam", hi=6)
side("gloam_peat_side", "gloam_peat_top", "grave_loam", hi=7)
side("glimmer_sod_side", "glimmer_sod", "silver_loam", glow=GLIM)
side("cinder_sod_side", "cinder_sod", "char_loam", glow=EMBER)
side("pale_sod_side", "pale_sod", "silver_loam", capk=0.8)
side("thorn_sod_side", "thorn_sod", "rose_loam", hi=6)
side("gravemoss_sod_side", "gravemoss_sod", "grave_loam", hi=6)
side("gore_sod_side", "gore_sod", "charnel_loam", hi=6)
side("dusk_sod_side", "dusk_sod_top", "gloam_loam")
