"""Soils, sods, sands and snow (texture round two, 19/12/2026): sampled bodies with the grain vanilla's terrain has.

Vanilla dirt is six tones spaced 15 to 25 apart in 1 to 3 pixel clumps with a few grey pebbles; grass tops are five tones in short strokes;
sand is six close tones in a fine grain (soft steps 0.6); snow is nearly flat.  So soils here are sampled with weak coupling and a wide
tone spread, sods with a stroke direction per kind, sands with a very small grain, and every face gets only the structure it needs
(clots, cracks, ripples, plates, glints).  Colours come from one base colour per block (the block's identity, read from the old art):
shadow cooler, light warmer, like vanilla's ramps.

    python tools/tex_soil.py --search [names]        store the best seeds in tools/tex_soil_seeds.json
Registered in finish_blocks.SPECS (SPECS below).
"""
import json
import zlib
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex_paint as P
import tex_stone as S
from tex_stone import merge, put, trace
from wood_ramp import ramp3

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"
SEEDS_FILE = Path(__file__).with_name("tex_soil_seeds.json")
SEEDS = json.loads(SEEDS_FILE.read_text()) if SEEDS_FILE.exists() else {}


def hx(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def lum(c):
    return .299 * c[0] + .587 * c[1] + .114 * c[2]


def keys_from(base):
    r, g, b = hx(base)
    dark = (r * .42 * .92, g * .42 * .97, min(255, b * .42 * 1.12 + 6))
    light = (min(255, r + (255 - r) * .42 + 7), min(255, g + (255 - g) * .42 + 3), max(0, b + (255 - b) * .42 - 7))
    return dark, (r, g, b), light


def palette(base, offs, sat=1.0):
    """Ramp around the base colour: `offs` are luminance offsets from the base's luminance."""
    lb = lum(hx(base))
    d, m, l = keys_from(base)
    return [tuple(int(h.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)) for h in ramp3([max(4, min(250, lb + o)) for o in offs], d, m, l, sat=sat)]


def emit_from_files(name):
    """Glow pixels the block already has (positions and strengths are part of its contract): [(x, y, rgb or None, strength)]."""
    s = BLOCK / f"{name}_s.png"
    if not s.exists():
        return []
    sa = np.asarray(Image.open(s).convert("RGBA"))
    g = BLOCK / f"{name}_glow.png"
    ga = np.asarray(Image.open(g).convert("RGBA")) if g.exists() else None
    out = []
    for y in range(16):
        for x in range(16):
            if sa[y, x, 3] > 0:
                col = tuple(int(v) for v in ga[y, x, :3]) if ga is not None and ga[y, x, 3] else None
                out.append((x, y, col, int(sa[y, x, 3])))
    return out


# ----------------------------------------------------------------------------------------------------------------- face kinds
SOIL_OFFS = (-34, -20, -9, 0, 12, 26)
SOIL_SH = [.07, .17, .24, .28, .16, .08]


def soil_levels(seed, fixed=None, jh=.4, jv=.4, temp=2.6, shares=SOIL_SH):
    return P.paint_fast(shares, jh, jv, seed, temp=temp, fixed=fixed)


def clumps(*pts):
    """Hand-placed pebbles or crumbs: each (x, y, level, w) is a w-pixel horizontal run."""
    d = {}
    for x, y, v, w in pts:
        for i in range(w):
            d[((x + i) % 16, y)] = v
    return d


SOD_OFFS = (-22, -12, -4, 5, 14, 25)


def sod_levels(seed, kind, fixed=None):
    sh = [.08, .18, .26, .26, .15, .07]
    if kind == "blades":
        return P.paint_fast(sh, .22, .75, seed, temp=2.3, fixed=fixed)
    if kind == "moss":
        return P.paint_fast(sh, .9, .9, seed, temp=2.2, fixed=fixed)
    if kind == "crystal":
        tgt = np.array([[2.5 + 1.3 * np.sin(((x + y) * 2 * np.pi) / 8.0 + .4 * np.sin(x * .9)) for x in range(16)] for y in range(16)])
        return P.paint_fast(6, .5, .5, seed, temp=1.6, bias=P.target_bias(tgt, 1.0, 6), fixed=fixed)
    if kind == "ash":
        return P.paint_fast([.14, .26, .28, .2, .1, .02], .55, .55, seed, temp=2.1, fixed=fixed)
    if kind == "clot":
        return S.cobble(6, seed, [(2, 2), (9, 1), (14, 5), (5, 7), (11, 10), (1, 12), (8, 14)], mortar=(0, 0, 1), base=3.2, light=1.0, jh=.5, jv=.5, temp=1.7, tone_jitter=.7, fixed=fixed)
    raise ValueError(kind)


SAND_OFFS = (-14, -8, -3, 2, 7, 13)


def sand_levels(seed, kind, fixed=None):
    sh = [.1, .2, .26, .24, .14, .06]
    if kind in ("crumb", "grain"):
        return P.paint_fast(sh, .28, .28, seed, temp=2.8, fixed=fixed)
    if kind in ("ripple", "dune", "drift"):
        amp = {"ripple": 1.3, "dune": 1.0, "drift": 1.1}[kind]
        tgt = np.array([[2.5 + amp * np.sin((y * 2 * np.pi) / 8.0 + x * (.5 if kind != "drift" else .15) + (3 if x > 8 else 0)) for x in range(16)] for y in range(16)])
        return P.paint_fast(6, .35, .35, seed, temp=2.4, bias=P.target_bias(tgt, .9, 6), fixed=fixed)
    raise ValueError(kind)


def side_of(top_k, top_pal, soil_k, soil_pal, depths):
    """A sod's side: its own top tones down to a ragged fringe, a darker step on the last fringe pixel, the soil below."""
    out = np.zeros((16, 16, 3), np.uint8)
    for x in range(16):
        d = depths[x] + 1 + (1 if depths[x] >= 5 else 0)  # vanilla's fringe is 3 to 5 pixels with longer drips
        for y in range(16):
            if y < d - 1:
                out[y, x] = top_pal[min(5, int(top_k[y, x]) + (1 if y == 0 else 0))]
            elif y == d - 1:
                out[y, x] = top_pal[max(0, int(top_k[y, x]) - 2)]
            else:
                out[y, x] = soil_pal[int(soil_k[y, x])]
    return out


# ----------------------------------------------------------------------------------------------------------------- recipes
RECIPES = {}  # name -> dict(kind=..., ...)
EMIT = {}


def soil(name, base, pebbles=(), sat=1.0, **kw):
    RECIPES[name] = dict(kind="soil", base=base, pebbles=pebbles, sat=sat, kw=kw)


def sod(name, base, style, soil_base=None, depths=None, sat=1.0, marks=None):
    RECIPES[name] = dict(kind="sod", base=base, style=style, sat=sat, marks=marks or {})
    if soil_base:
        RECIPES[name + "_side"] = dict(kind="side", top=name, soil=soil_base, depths=depths, base=base, sat=sat)


def sand(name, base, style, sat=1.0, marks=None):
    RECIPES[name] = dict(kind="sand", base=base, style=style, sat=sat, marks=marks or {})


# soils: base colour from the old art, pebbles or crumbs are the soil's own accent
soil("pale_loam", "#645e56", pebbles=((3, 4, 5, 2), (11, 10, 5, 2), (7, 14, 0, 2)))
soil("rose_loam", "#69352a", pebbles=((2, 9, 5, 2), (12, 3, 5, 1), (8, 6, 0, 2)))
soil("grave_loam", "#29221f", pebbles=((5, 3, 5, 2), (13, 11, 5, 2), (9, 8, 0, 1)))
soil("charnel_loam", "#4b251f", pebbles=((4, 11, 5, 2), (12, 5, 5, 2), (8, 1, 0, 2)))
soil("char_loam", "#1d1715")
soil("silver_loam", "#464d5c", pebbles=((6, 12, 5, 2),))
soil("gloam_loam", "#625163", pebbles=((3, 7, 5, 2), (11, 12, 5, 2), (7, 2, 0, 2)))
soil("blood_mud", "#692828", pebbles=((9, 4, 0, 2), (3, 11, 0, 2)))

# sods: top and side
sod("pale_sod", "#b8b4c8", "blades", "pale_loam", [3, 4, 2, 3, 5, 3, 2, 4, 3, 5, 4, 2, 3, 4, 3, 2])
sod("cinder_sod", "#372923", "ash", "char_loam", [4, 3, 5, 3, 4, 2, 4, 5, 3, 4, 3, 5, 4, 3, 4, 3])
sod("glimmer_sod", "#58709a", "crystal", "silver_loam", [3, 4, 3, 2, 4, 5, 3, 3, 4, 2, 3, 4, 5, 3, 3, 4])
sod("thorn_sod", "#8a1e34", "blades", "rose_loam", [4, 3, 5, 4, 3, 4, 5, 3, 4, 3, 4, 5, 4, 3, 5, 3])
sod("gravemoss_sod", "#2a3f2f", "moss", "grave_loam", [4, 5, 3, 4, 3, 5, 4, 3, 4, 4, 5, 3, 4, 3, 5, 4])
sod("gore_sod", "#982939", "clot", "charnel_loam", [3, 5, 4, 3, 4, 5, 3, 4, 3, 5, 4, 4, 3, 5, 3, 4])
sod("dusk_sod_top", "#632444", "blades")
RECIPES["dusk_sod_side"] = dict(kind="side", top="dusk_sod_top", soil="#57394a", depths=[3, 2, 4, 3, 2, 3, 4, 3, 2, 4, 3, 3, 2, 4, 3, 2], base="#632444", sat=1.0)

# the Limiar ground
sod("twilight_sod_top", "#4f8b79", "blades")
RECIPES["twilight_sod_side"] = dict(kind="side", top="twilight_sod_top", soil="#4a4452", depths=[3, 4, 3, 2, 4, 5, 3, 3, 4, 2, 3, 4, 3, 5, 3, 3], base="#4f8b79", sat=1.0)
sod("gloam_peat_top", "#33384b", "moss")
RECIPES["gloam_peat_side"] = dict(kind="side", top="gloam_peat_top", soil="#232733", depths=[2, 3, 2, 4, 3, 2, 3, 4, 2, 3, 3, 4, 2, 3, 2, 4], base="#33384b", sat=1.0)

# sands
sand("bone_sand", "#c8c0aa", "crumb")
sand("dune_sand", "#cc9746", "ripple")
sand("ash_sand", "#544e4c", "drift")
sand("blood_sand", "#7f1d21", "dune")
sand("salt_sand", "#d6d2cc", "grain")
sand("mirror_sand", "#c4cbdf", "crumb")

SOIL_NAMES = [n for n, r in RECIPES.items()]
SIDES = {n: r for n, r in RECIPES.items() if r["kind"] == "side"}


def seed_of(name):
    return SEEDS.get(name, 1)


def pal_of(r):
    offs = {"soil": SOIL_OFFS, "sod": SOD_OFFS, "sand": SAND_OFFS}[r["kind"] if r["kind"] != "side" else "sod"]
    return palette(r["base"], offs, r.get("sat", 1.0))


def fixed_for(name, r, emits):
    f = {}
    for x, y, col, e in emits:
        f[(x, y)] = 0
    return f


def levels(name, seed=None):
    r = RECIPES[name]
    sd = seed_of(name) if seed is None else seed
    emits = EMIT_CACHE.setdefault(name, emit_from_files(name))
    fx = {(x, y): 0 for x, y, _, _ in emits}
    if r["kind"] == "soil":
        fx.update(clumps(*r["pebbles"]))
        return soil_levels(sd, fx, **r["kw"])
    if r["kind"] == "sod":
        return sod_levels(sd, r["style"], fx)
    if r["kind"] == "sand":
        return sand_levels(sd, r["kind"] if False else r["style"], fx)
    raise ValueError(name)


EMIT_CACHE = {}


def render(name, seed=None):
    r = RECIPES[name]
    if r["kind"] == "side":
        top = RECIPES[r["top"]]
        tk = levels(r["top"])
        if r["soil"].startswith("#"):
            sp = palette(r["soil"], SOIL_OFFS, 1.0)
            sk = soil_levels(seed_of(name) if seed is None else seed)
        else:  # the side shows the soil block's own face
            sp, sk = pal_of(RECIPES[r["soil"]]), levels(r["soil"])
        tp = [np.array(c, float) for c in pal_of(top)]
        l3 = .299 * tp[3][0] + .587 * tp[3][1] + .114 * tp[3][2]
        if l3 < 80:  # dark sods: the fringe was lost against a soil of the same darkness; lift it and sink the soil a little
            f = min(1.9, 80.0 / max(l3, 20))
            tp = [np.clip(c * f + 6, 0, 255) for c in tp]
            sp = [np.clip(np.array(c, float) * .86, 0, 255) for c in sp]
        tp = [tuple(int(round(v)) for v in c) for c in tp]
        sp = [tuple(int(round(v)) for v in c) for c in sp]
        return side_of(tk, tp, sk, sp, r["depths"])
    k = levels(name, seed)
    return P.colour(k, pal_of(r))


def spec(name):
    rgb = render(name)
    em = EMIT_CACHE.get(name) or emit_from_files(name)
    if em:
        r = RECIPES[name]
        pl = pal_of(r if r["kind"] != "side" else RECIPES[r["top"]])
        out = []
        for x, y, col, e in em:
            c = col if col else tuple(pl[-1])
            out.append((x, y, c, e))
            rgb[y, x] = tuple(int(v * .8) for v in c) if col else c
        return rgb, out
    return rgb


def search(names=None, count=24):
    import tex_metric as M
    want = dict(cl=(1.6, 2.6), step=(0.05, 0.6), lowf=(0.0, 0.14))
    out = dict(SEEDS)
    for n in names or [x for x, r in RECIPES.items() if r["kind"] != "side"]:
        best = None
        b0 = zlib.crc32(n.encode()) % 900
        for sd in range(b0, b0 + count):
            rgb = P.colour(levels(n, sd), pal_of(RECIPES[n]))
            s, m = P.score(rgb, want)
            if best is None or s < best[0]:
                best = (s, sd)
        out[n] = best[1]
        print(f"{n:22s} seed {best[1]} score {best[0]:.2f}")
    SEEDS_FILE.write_text(json.dumps(out, indent=1, sort_keys=True))


SPECS = {n: (lambda n=n: spec(n)) for n in RECIPES}

if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "--search":
        search(a[1:] or None)
