"""Recipes of the stone family (see tex_stone.py).  Each entry: name -> (maker(seed) -> levels, palette, seed)."""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex_paint as P
import tex_stone as S

trace, put, merge, pal = S.trace, S.put, S.merge, S.pal
SEEDS_FILE = Path(__file__).with_name("tex_stone_seeds.json")
SEEDS = json.loads(SEEDS_FILE.read_text()) if SEEDS_FILE.exists() else {}

# name: [palette, maker].  palette = (lums, dark, mid, light, sat); maker(seed) -> levels.  STONE shares are listed once.
SH5 = [.18, .32, .28, .15, .07]
LAY = {}


def add(name, lums, keys, maker, sat=.9):
    LAY[name] = (pal(lums, *keys, sat=sat), maker)


def L5(b, a=(18, 8, 0, 10, 22)):
    return [b - a[0], b - a[1], b - a[2], b + a[3], b + a[4]]


# --- gloamstone family (Limiar: dusk-blue grey) -------------------------------------------------------------------------------
GLOAM = ("#3a4062", "#6a7190", "#a0a8c4")
add("gloamstone", L5(115), GLOAM, lambda sd: S.solid(5, sd, SH5, 2.2, 0.0, 2.4))
add("cobbled_gloamstone", [60, 76, 92, 103, 114, 126], GLOAM,
    lambda sd: S.cobble(6, sd, [(2, 1), (8, 2), (13, 1), (5, 6), (11, 6), (1, 9), (8, 10), (14, 10), (4, 13), (11, 14)], mortar=(0, 0, 1), base=3.6, light=1.1, tone_jitter=.9))
add("polished_gloamstone", L5(126, (12, 6, 0, 7, 14)), GLOAM, lambda sd: S.polished(5, sd, SH5, True))

# --- nightstone and abyssal slate (the Gehena dark) ---------------------------------------------------------------------------
NIGHT = ("#0c0c16", "#2a2a3a", "#50506a")
add("nightstone", [30, 37, 44, 51, 61], NIGHT, lambda sd: S.solid(5, sd, [.16, .3, .3, .16, .08], 1.6, .45, 2.2))
add("polished_nightstone", [40, 46, 52, 58, 66], NIGHT, lambda sd: S.polished(5, sd, SH5, True))
SLATE = ("#0a0910", "#221f2a", "#46404f")
add("abyssal_slate", [26, 33, 40, 47, 57], SLATE,
    lambda sd: S.strata(5, sd, [(3, 0), (2, -.8), (4, .5), (3, -.4), (4, .3)], SH5))
add("abyssal_slate_top", [30, 36, 42, 48, 56], SLATE, lambda sd: S.solid(5, sd, SH5, .9, .9, 2.0))
add("cobbled_abyssal_slate", [18, 28, 38, 46, 55, 66], SLATE,
    lambda sd: S.cobble(6, sd, [(2, 2), (9, 1), (13, 4), (5, 7), (10, 9), (1, 11), (7, 13), (14, 14)], mortar=(0, 0, 1), base=3.4, light=1.0, tone_jitter=.9))


EMIT = {}  # name -> [(x, y, rgb, strength)]; those pixels are fixed to level 0 in the body and glow in the overlay


def glowing(name, pts):
    EMIT[name] = pts


# --- basalt: columns, seams, rings --------------------------------------------------------------------------------------------
BAS = ("#161412", "#403c38", "#756e66")
add("ashen_basalt", [32, 41, 49, 57, 66, 77], BAS,
    lambda sd: S.columns(6, sd, "3445 5434 4543 3454", fixed=merge(put(trace(5, 0, "dddddddddd"), 0), put(trace(12, 5, "dddddddddd"), 0), put(trace(9, 12, "ddd"), 0))))
add("ashen_basalt_top", [40, 50, 58, 66, 75, 86], BAS, lambda sd: S.rings(6, sd, spacing=2.6, amp=1.2, octagon=True))
add("polished_ashen_basalt", [50, 58, 66, 74, 83, 95], BAS,
    lambda sd: S.columns(6, sd, "4444 4544 4454 4444", jh=.5, jv=1.2, weight=1.6, step=.5, fixed=merge(put(trace(7, 0, "dddddddddddddddd"), 1), put(trace(8, 0, "dddddddddddddddd"), 4))))
add("polished_ashen_basalt_top", [48, 56, 64, 72, 81, 92], BAS, lambda sd: S.rings(6, sd, spacing=4.4, amp=.7, octagon=True))
add("smooth_ashen_basalt", [58, 65, 72, 79, 88, 98], BAS, lambda sd: S.polished(6, sd, None, False, jh=.7, jv=.7, temp=1.7))

# --- cinderslate: slate strata cut by ember cracks ------------------------------------------------------------------------------
CIN = ("#14111a", "#3b3740", "#7a727e")
CRACK = merge(put(trace(3, 1, "ddlddrdd"), 0), put(trace(11, 6, "dddldrd"), 0), put(trace(6, 12, "ddrd"), 0))
add("cinderslate", [26, 38, 48, 57, 67, 79], CIN,
    lambda sd: S.strata(6, sd, [(3, .3), (2, -.7), (4, .4), (3, -.4), (4, .2)], None, fixed=merge(CRACK, {(3, 3): 0, (11, 10): 0, (7, 14): 0})))
glowing("cinderslate", [(3, 3, (0xd6, 0x5d, 0x15), 254), (11, 10, (0xd6, 0x5d, 0x15), 254), (7, 14, (0xa6, 0x3a, 0x0b), 170)])

# --- rimeslate: frozen blue slate, frost along the strata -----------------------------------------------------------------------
RIME = ("#26354a", "#566b84", "#aec4da")
FROST = merge(put(trace(1, 1, "RRRrR"), 6), put(trace(10, 4, "Rr"), 6), put(trace(12, 5, "RR"), 5), put(trace(0, 9, "RRR"), 6), put(trace(6, 12, "RRRRRRL"), 6),
              put(trace(7, 13, "RR"), 5), put([(14, 13)], 6), put([(5, 6)], 5), put([(11, 9), (12, 9), (12, 10)], 5))
add("rimeslate", [50, 66, 82, 98, 114, 132, 176], RIME,
    lambda sd: S.strata(7, sd, [(3, .3), (2, -.9), (4, .6), (3, -.5), (4, .4)], None, fixed=FROST))

# --- hollowstone: pale porous stone with pits, two pale motes -------------------------------------------------------------------
HOLL = ("#667080", "#909caa", "#d0deec")
PITS = merge(put([(4, 2), (5, 2), (5, 3)], 0), put([(5, 4)], 1), put([(12, 5)], 0), put([(12, 6), (13, 6)], 1), put([(7, 8), (8, 8), (9, 8)], 0),
             put([(8, 9), (9, 9)], 1), put([(2, 13), (2, 14)], 0), put([(3, 14)], 1), put([(14, 11)], 0), put([(10, 0)], 0))
add("hollowstone", [112, 128, 142, 154, 166, 182], HOLL,
    lambda sd: S.solid(6, sd, [.08, .16, .26, .26, .16, .08], .8, .8, 2.0, fixed=merge(PITS, {(1, 11): 0, (10, 13): 0})))
glowing("hollowstone", [(1, 11, (0xea, 0xf6, 0xff), 220), (10, 13, (0xea, 0xf6, 0xff), 220)])

# --- mirrorstone: smooth silver with two gleams -----------------------------------------------------------------------------------
MIR = ("#8a96aa", "#b8c3d5", "#f0f6fc")
add("mirrorstone", [168, 180, 192, 204, 218], MIR,
    lambda sd: S.polished(5, sd, None, False, jh=.9, jv=.9, temp=1.5, fixed=put(trace(4, 3, "rrrrr"), 4)))

# --- spirestone: violet-black shards ------------------------------------------------------------------------------------------------
SPIRE = ("#0a0612", "#2a1e3c", "#5c4a7c")
add("spirestone", [44, 52, 60, 68, 78, 92], SPIRE, lambda sd: S.columns(6, sd, "3344 5443 3454 4334", jh=.3, jv=1.4, temp=1.7, step=.6))

# --- saltstone: crusted white with a few crystal glints -------------------------------------------------------------------------------
SALT = ("#8e8a86", "#c1bdb7", "#f4f2ee")
add("saltstone", [148, 164, 178, 190, 202, 218], SALT,
    lambda sd: S.solid(6, sd, [.08, .16, .26, .26, .16, .08], .55, .55, 1.9, fixed=merge(put(trace(2, 3, "rr"), 5), put(trace(11, 4, "lL"), 5), put(trace(6, 10, "rr"), 5), put(trace(13, 12, "rr"), 5))), sat=.7)

# --- rosestone: pink granite --------------------------------------------------------------------------------------------------------------
ROSE = ("#5a3038", "#96626c", "#d0a0a6")
add("rosestone", [78, 90, 101, 112, 123, 136, 150], ROSE,
    lambda sd: S.solid(7, sd, [.06, .12, .18, .24, .2, .13, .07], .45, .45, 2.4, fixed=merge(put([(3, 4), (4, 4)], 0), put([(11, 9), (11, 10)], 0), put([(7, 14), (8, 14)], 0))))

# --- catacomb slate and dune sandstone ------------------------------------------------------------------------------------------------
CAT = ("#20242a", "#464b52", "#848c96")
add("catacomb_slate", [46, 57, 67, 76, 86, 98], CAT, lambda sd: S.strata(6, sd, [(2, .3), (3, -.6), (4, .4), (2, -.3), (3, .7), (2, -.5)], None))
SAND = ("#8a5a28", "#c79b48", "#f0d690")
add("dunesandstone", [126, 140, 152, 162, 174, 188], SAND,
    lambda sd: S.strata(6, sd, [(5, .3), (1, -1.6), (6, .2), (1, -1.6), (3, .3)], None, edge=False, jh=.9, jv=.7, temp=1.9))

# --- gravel ---------------------------------------------------------------------------------------------------------------------------
GRV = ("#3a3c4a", "#8a91a9", "#d0d6e8")
add("pale_gravel", [92, 106, 120, 133, 146, 159, 173, 190], GRV,
    lambda sd: S.solid(8, sd, [.06, .12, .17, .2, .18, .13, .09, .05], .35, .35, 2.1))
EMB = ("#14100e", "#473f3c", "#8a7c74")
add("ember_gravel", [32, 42, 52, 62, 72, 84, 98, 112], EMB,
    lambda sd: S.solid(8, sd, [.06, .12, .17, .2, .18, .13, .09, .05], .35, .35, 2.1, fixed={(12, 3): 0, (7, 14): 0}))
glowing("ember_gravel", [(12, 3, (0xd6, 0x5d, 0x15), 254), (7, 14, (0xa6, 0x3a, 0x0b), 170)])


# --- masonry of the stones above: one layout each (course heights incl. the mortar bed, widths per course) ----------------------
STD = ([4, 4, 4, 4], [[8, 8], [4, 8, 4], [8, 8], [4, 8, 4]])
BR = {
    "gloamstone_bricks": (115, GLOAM, STD),
    "hollowstone_bricks": (135, HOLL, ([5, 5, 6], [[10, 6], [6, 10], [8, 8]])),
    "mirrorstone_bricks": (190, MIR, ([4, 4, 4, 4], [[6, 10], [10, 6], [8, 8], [12, 4]])),
    "rimeslate_bricks": (86, RIME, STD),
    "spirestone_bricks": (40, SPIRE, ([5, 5, 6], [[8, 8], [4, 8, 4], [8, 8]])),
    "saltstone_bricks": (188, SALT, ([4, 4, 4, 4], [[5, 6, 5], [8, 8], [6, 10], [4, 8, 4]])),
    "rosestone_bricks": (124, ROSE, STD),
    "catacomb_slate_bricks": (70, CAT, ([4, 4, 4, 4], [[4, 4, 4, 4], [2, 4, 4, 4, 2], [4, 4, 4, 4], [2, 4, 4, 4, 2]])),
    "dunesandstone_bricks": (160, SAND, ([4, 4, 4, 4], [[8, 8], [4, 8, 4], [8, 8], [4, 8, 4]])),
    "cinderslate_bricks": (46, CIN, ([4, 4, 4, 4], [[8, 8], [4, 8, 4], [8, 8], [4, 8, 4]])),
}
BR_LIFT = {"spirestone_bricks": 64, "cinderslate_bricks": 66, "catacomb_slate_bricks": 76, "rimeslate_bricks": 90, "gloamstone_bricks": 118}
for _n, (_b, _keys, (_h, _w)) in BR.items():
    # round three: the mortar sits at most 34 luminance under the body (vanilla stone bricks 37), near-black bricks are lifted to a readable body
    import tex_masonry as _TM
    _pl = _TM.lums(BR_LIFT.get(_n, _b), 34)
    add(_n, _pl, _keys, (lambda sd, _h=_h, _w=_w: S.bricks(6, sd, _h, _w, base=3.3, lit=1.1, jitter=.8, temp=1.15)))

FACES = list(LAY)


def levels(name, seed=None):
    pl, mk = LAY[name]
    sd = SEEDS.get(name, 1) if seed is None else seed
    return pl, mk(sd)


def render(name, seed=None):
    pl, k = levels(name, seed)
    return P.colour(k, pl)


def search(names=None, count=16):
    import zlib
    """Pick and store the seed whose face is closest to the vanilla stone band (cluster size, soft steps, structure share)."""
    out = dict(SEEDS)
    for n in names or FACES:
        pl, mk = LAY[n]
        b0 = zlib.crc32(n.encode()) % 900
        s, sd, _ = S.best_seed(mk, range(b0, b0 + count), pl)
        out[n] = sd
        print(f"{n:28s} seed {sd} score {s:.2f}")
    SEEDS_FILE.write_text(json.dumps(out, indent=1, sort_keys=True))
    return out


def spec(n):
    rgb = render(n)
    if n in EMIT:
        if n == "cinderslate_bricks":  # the ember sits in the mortar: a dim ember in the body, the overlay carries the glow
            for x, y, c, e in EMIT[n]:
                rgb[y, x] = tuple(int(v * .6) for v in c)
        return rgb, EMIT[n]
    return rgb


def _emit_bricks():
    import tex_soil as SO
    pts = SO.emit_from_files("cinderslate_bricks")
    EMIT["cinderslate_bricks"] = [(x, y, (0xd6, 0x5d, 0x15), e) for x, y, _, e in pts]


_emit_bricks()
SPECS = {n: (lambda n=n: spec(n)) for n in FACES}

if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "--search":
        search(a[1:] or None)
