"""Flesh, sinew, bone, coral rock, mire and ice (texture round two, 19/12/2026): the Gehena and Limiar materials that are not stone or soil.

Same method as tex_stone.py and tex_soil.py (palette from one base colour, a face kind, hand-placed structure, a stored seed).
Flesh is lumps with soft creases (vanilla netherrack's structure), sinew is taut vertical strands with a few lit tendons, bone is lanes with
grooves and growth rings, coral rock is porous, ice is long diagonal bands.
"""
import json
import sys
import zlib
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex_paint as P
import tex_soil as SO
import tex_stone as S
from tex_stone import merge, put, trace

SEEDS_FILE = Path(__file__).with_name("tex_organic_seeds.json")
SEEDS = json.loads(SEEDS_FILE.read_text()) if SEEDS_FILE.exists() else {}
REC = {}
EMIT = {}


def add(name, base, offs, maker, sat=1.0):
    REC[name] = (SO.palette(base, offs, sat), maker)


O6 = (-30, -17, -6, 5, 16, 28)
add("flesh_block", "#9f2a39", O6, lambda sd: S.cobble(6, sd, [(3, 2), (10, 1), (14, 6), (6, 8), (1, 10), (11, 12), (7, 15)], mortar=(1, 1, 0), base=3.3, light=1.0, jh=.5, jv=.5, temp=1.6, tone_jitter=.6))
add("sinew_block", "#9b222f", O6, lambda sd: S.columns(6, sd, "3545 5334 4553 4354", jh=.6, jv=1.1, temp=2.2, step=.8,
    fixed=merge(put(trace(3, 1, "dddldd"), 5), put(trace(9, 6, "ddrddd"), 5), put(trace(13, 0, "ddldd"), 5), put(trace(6, 10, "dddr"), 5))))
add("sinew_block_top", "#a2595b", (-34, -20, -8, 4, 16, 30), lambda sd: S.rings(6, sd, spacing=4.2, amp=.6))
PITS = merge(*[put([(x, y), (x + 1, y)], 0) for (x, y) in ((3, 3), (11, 2), (7, 8), (13, 11), (2, 12))], *[put([(x, y + 1), (x + 1, y + 1)], 1) for (x, y) in ((3, 3), (11, 2), (7, 8), (13, 11), (2, 12))])
add("bloodcoral_rock", "#90232c", O6, lambda sd: S.solid(6, sd, [.08, .16, .26, .26, .16, .08], .8, .8, 2.0, fixed=PITS))
OB = (-26, -15, -6, 3, 12, 22)
add("bone_mass", "#c0b494", OB, lambda sd: S.columns(6, sd, "4454 5444 4545 4454", jh=.4, jv=1.4, temp=1.8, step=.5, fixed=merge(put(trace(4, 0, "ddddddddd"), 1), put(trace(11, 6, "dddddddddd"), 1))))
add("bone_mass_top", "#a09374", OB, lambda sd: S.rings(6, sd, spacing=3.4, amp=1.2))
add("veinrock", "#58222a", (-22, -13, -5, 4, 14, 26), lambda sd: S.solid(6, sd, [.1, .2, .26, .24, .14, .06], 1.0, .5, 2.0,
    fixed=merge(put(trace(11, 10, "rdrd"), 0), put(trace(2, 2, "ddrdd"), 0), put(trace(8, 13, "Rr"), 0))))
EMIT["veinrock"] = [(13, 13, (199, 39, 59), 254)]
add("gravemire", "#455548", SO.SOD_OFFS, lambda sd: SO.sod_levels(sd, "moss"))
# ground covers (full-tile, opaque): moss kind has vanilla moss_block's soft lumps and small clumps
add("mist_moss", "#5d8e8d", SO.SOD_OFFS, lambda sd: SO.sod_levels(sd, "moss"))
add("grave_moss", "#4e624c", SO.SOD_OFFS, lambda sd: SO.sod_levels(sd, "moss"))
add("mourning_grass", "#662149", SO.SOD_OFFS, lambda sd: SO.sod_levels(sd, "blades"))
add("frost_lichen", "#608bac", SO.SOD_OFFS, lambda sd: SO.sod_levels(sd, "crystal"))


def _ice(seed, amp=1.2, w=1.0, streaks=(), cracks=()):
    tgt = np.array([[2.5 + amp * np.sin(((x + y) * 2 * np.pi * 2) / 16.0 + .9 * np.sin(x * .7)) for x in range(16)] for y in range(16)])
    fx = merge(*[put(trace(x, y, m), 5) for x, y, m in streaks], *[put(trace(x, y, m), 1) for x, y, m in cracks])
    return P.paint_fast(6, .55, .55, seed, temp=1.5, bias=P.target_bias(tgt, w, 6), fixed=fx)


OI = (-24, -14, -5, 5, 15, 28)
add("sorrow_ice", "#6e7bbd", OI, lambda sd: _ice(sd, streaks=[(2, 3, "rrrr"), (9, 10, "rrrrr")]))
add("packed_sorrow_ice", "#7987cc", OI, lambda sd: _ice(sd, amp=1.5, w=.8, streaks=[(5, 1, "rrrr"), (1, 9, "rrr"), (11, 6, "rrrr")], cracks=[(8, 3, "rdr"), (3, 12, "rrd")]))
add("rime_snow_block", "#e7f0f8", (-9, -5, -2, 1, 4), lambda sd: S.solid(5, sd, [.12, .3, .32, .18, .08], .6, .6, 1.9), sat=.8)

# round three: the illustrated organic faces that round two left (their glow pixels keep their positions and colours)
_VF = SO.emit_from_files("veined_flesh")
EMIT["veined_flesh"] = [(x, y, c or (255, 58, 74), e) for x, y, c, e in _VF]
add("veined_flesh", "#951d33", O6, lambda sd: S.cobble(6, sd, [(2, 2), (9, 1), (14, 5), (5, 8), (11, 10), (1, 12), (8, 14)], mortar=(1, 0, 0), base=3.2, light=1.0, jh=.5, jv=.5, temp=1.5,
    tone_jitter=.6, fixed={(x, y): 0 for x, y, _, _ in _VF}))
add("marrow_block", "#d8c08a", (-34, -21, -9, 3, 14, 26), lambda sd: S.solid(6, sd, [.08, .14, .22, .26, .2, .1], .7, .7, 1.9,
    fixed=merge(*[put([(x, y), (x + 1, y), (x, y + 1)], 0) for (x, y) in ((3, 2), (10, 4), (6, 9), (13, 12), (1, 13))], *[put([(x + 1, y + 1)], 1) for (x, y) in ((3, 2), (10, 4), (6, 9), (13, 12), (1, 13))])))
_PO = SO.emit_from_files("profane_obsidian")
EMIT["profane_obsidian"] = [(x, y, c or (199, 39, 59), e) for x, y, c, e in _PO]
add("profane_obsidian", "#2a1d40", (-22, -13, -5, 3, 16, 38), lambda sd: S.solid(6, sd, [.24, .3, .22, .13, .08, .03], 1.2, 1.2, 1.5,
    fixed={(x, y): 0 for x, y, _, _ in _PO}))

FACES = list(REC)


def render(name, seed=None):
    pl, mk = REC[name]
    sd = SEEDS.get(name, zlib.crc32(name.encode()) % 900) if seed is None else seed
    return P.colour(mk(sd), pl)


def search(names=None, count=20):
    want = dict(cl=(1.8, 3.2), step=(0.2, 0.6), lowf=(0.0, 0.14))
    out = dict(SEEDS)
    for n in names or FACES:
        pl, mk = REC[n]
        b0 = zlib.crc32(n.encode()) % 900
        best = None
        for sd in range(b0, b0 + count):
            s, _ = P.score(P.colour(mk(sd), pl), want)
            if best is None or s < best[0]:
                best = (s, sd)
        out[n] = best[1]
        print(f"{n:22s} seed {best[1]} score {best[0]:.2f}")
    SEEDS_FILE.write_text(json.dumps(out, indent=1, sort_keys=True))


def spec(n):
    rgb = render(n)
    if n in EMIT:
        for x, y, c, e in EMIT[n]:
            rgb[y, x] = tuple(int(v * .7) for v in c)
        return rgb, EMIT[n]
    return rgb


SPECS = {n: (lambda n=n: spec(n)) for n in FACES}

if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "--search":
        search(a[1:] or None)
