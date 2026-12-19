"""Scythes, sickles, axes and cleavers, round nine (19/12/2026): every head hand-drawn from ASCII, one silhouette and one set of details each.

Round eight drew the scythes as arcs of one generator and the owner saw recolours (crimson and sanguine the same sickle in two reds, gehenite_reaper
and last_night one frame in two blues).  Here each head is its own drawing on vanilla's tool footprint (a one pixel handle on the anti-diagonal whose
outline gives the three pixel stripe, 55 to 80 px in all):

    crimson_scythe   broad crescent, tip down, three teeth on the inner edge, red wraps on the haft
    sanguine_scythe  long straight blade running left with a blood groove and a hooked tip, drops hanging, a spiked finial above the socket
    reaper_scythe    a rib of bone with knuckle knobs along the back, a vertebra haft
    gehenite_reaper  three crystal prongs rising from the haft, no crescent at all
    last_night       a full crescent moon on the haft, tips up and down, a star at the socket
    carrion_sickle   a short bird beak hook, ragged back, green ooze, a rag wrap and a ring pommel
    skullsplitter    a bearded axe, long bit swept below the haft, a spike behind, rivets
    ripper_cleaver   a rectangular slab with a saw edge, a hanging hole and a riveted tang

    python tools/tex9_polearms.py [--out DIR] [names ...]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex7_draw as D
import tex8_lib as L


def pal(**r):
    p = {}
    for letters, (base, dark, light) in r.items():
        for ch, c in zip(letters, D.ramp(base, 5, dark, light)):
            p[ch] = c
    return p


WOOD = dict(fghij=("#7a4c26", .42, 1.45))
BONE = dict(klmno=("#d8d0b4", .42, 1.15))
CRIM = dict(pqrst=("#c43a4a", .38, 1.45))
PINK = dict(uvwxy=("#e08088", .42, 1.3))
PURP = dict(ABCDE=("#7a52a8", .35, 1.55))
NAVY = dict(FGHIJ=("#3c4c7e", .38, 1.7))
GREY = dict(abcde=("#98a2b8", .38, 1.6))
GRN = dict(KLMNO=("#8a9a58", .38, 1.3))
EXTRA = {"W": (255, 255, 255), "R": (170, 24, 40), "S": (236, 238, 252), "Z": (58, 40, 54), "Y": (214, 184, 70), "X": (96, 214, 120),
         "V": (150, 70, 90)}

# ---------------------------------------------------------------------------------------------- the drawings (body only; the outline is added)
ART = {}


def handle(g, p0, p1, light="h", dark="g", cap="j", wrap=()):
    n = max(abs(p1[0] - p0[0]), abs(p1[1] - p0[1]))
    for i in range(n + 1):
        x = round(p0[0] + (p1[0] - p0[0]) * i / n)
        y = round(p0[1] + (p1[1] - p0[1]) * i / n)
        g[y][x] = light if i % 2 else dark
        if i in wrap:
            g[y][x] = wrap[i] if isinstance(wrap, dict) else wrap
    g[p0[1]][p0[0]] = cap


def make(rows, hnd, **kw):
    rows = [r.ljust(16, ".") for r in rows]
    rows += ["." * 16] * (16 - len(rows))
    assert len(rows) == 16 and all(len(r) == 16 for r in rows)
    g = [list(r) for r in rows]
    # handle first, head drawn over it
    base = [["."] * 16 for _ in range(16)]
    handle(base, *hnd, **kw)
    for y in range(16):
        for x in range(16):
            if g[y][x] == ".":
                g[y][x] = base[y][x]
    return ["".join(r) for r in g]


ART["crimson_scythe"] = ((
    "................",
    "................",
    "....tttt........",
    "..ttssrrq.......",
    ".tsrq..qrrq.....",
    ".tsq....qrrY....",
    ".sqq.....Y......",
    ".q.q............",
    ".q..............",
), ((3, 13), (10, 6)), {**WOOD, **CRIM}, dict(wrap={2: "R", 3: "R", 6: "R"}))

ART["sanguine_scythe"] = ((
    "................",
    "............v...",
    "............w...",
    "....yyyyyyyyyw..",
    "..yyWxxRRRxxxY..",
    ".yxv.vvvvvv.....",
    ".y....R.R.......",
    ".v......R.......",
), ((3, 13), (11, 5)), {**WOOD, **PINK}, {})

ART["reaper_scythe"] = ((
    "................",
    "........o.......",
    "....o.nnnn......",
    ".nnnnmmllllk....",
    ".nmlkkkkkk......",
    ".nk.............",
    ".k..............",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
), ((3, 13), (11, 5)), BONE, dict(light="m", dark="l", cap="n", wrap={2: "o", 5: "o", 8: "o"}))

ART["gehenite_reaper"] = ((
    "................",
    ".........W......",
    "........EDC.....",
    "....E...EDC.....",
    "...EDC..DCB..E..",
    "...EDCB.DCB.EDC.",
    "....DCBBDCBEDCB.",
    ".....DCBDCBDCB..",
    "......DCBCBB....",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
), ((3, 13), (9, 7)), PURP, dict(light="B", dark="A", cap="A"))

ART["last_night"] = ((
    "................",
    ".......JJJJ.....",
    ".....JJIIH......",
    "....JIIH........",
    "....JIH...S.....",
    "....JIH..SWS....",
    "....JIIH..S.....",
    ".....JIIH.......",
    "......IHHGG.....",
    ".......HGGGG....",
), ((2, 14), (6, 10)), NAVY, dict(light="G", dark="F", cap="F"))

ART["carrion_sickle"] = ((
    "................",
    "................",
    "........NN.M....",
    ".......NMLMN....",
    "......NL..KMN...",
    ".....NK....LMN..",
    ".....K.....KM...",
    ".....X....NLN...",
    ".....X..........",
), ((3, 13), (9, 8)), {**WOOD, **GRN}, dict(wrap={2: "V", 3: "V"}))

ART["skullsplitter"] = ((
    "................",
    "..e.......e.....",
    ".edc.....ecb....",
    ".edcbbbbdcb.....",
    ".edcWWWbcb......",
    ".edcZWZbb.......",
    ".edcbWbb........",
    "..edcbb.........",
    "...ed...........",
), ((3, 13), (10, 6)), {**WOOD, **GREY}, {})

ART["ripper_cleaver"] = ((
    "................",
    "................",
    "....eeeeee......",
    "...eddcccbb.....",
    "..edddccbbb.....",
    "...eddZccbb.....",
    "..edccZcbbb.....",
    "...edccccb......",
    "..edcccbbb......",
    "...ecbbb........",
), ((3, 13), (8, 9)), {**WOOD, **GREY}, {})


ICE = dict(IJKLM=("#6fb4d8", .35, 1.6))
SUN = dict(pqrst=("#e0a82c", .38, 1.5))

ART["moonclaw"] = ((
    "................",
    "........M.......",
    ".......MLM......",
    "....M..ML.......",
    "...MLM.ML...M...",
    "...ML..MKM.MLM..",
    "..MLK...KKMLK...",
    "..ML.....KLKK...",
    "..K......MK.K...",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
), ((3, 13), (9, 8)), {**WOOD, **ICE}, {})

ART["sunlance"] = ((
    "................",
    "................",
    ".............Wt.",
    "............tWs.",
    "...........tWsr.",
    "......t...tWsr..",
    ".......tt.qsr...",
    "........tqr.....",
    ".........rs.....",
    "..........sr....",
), ((2, 14), (8, 8)), {**WOOD, **SUN}, dict(wrap={3: "q"}))


def build():
    out = {}
    for n, (rows, hnd, ramps, kw) in ART.items():
        p = {**pal(**ramps), **EXTRA}
        out[n] = L.outlined(make(rows, hnd, **kw), p, .5, lit=1.55)
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    out = L.out_dir(a)
    names = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] != "--out")]
    imgs = build()
    for n, arr in imgs.items():
        if not names or n in names:
            L.save_arr(n, arr, out)
    import weapons
    for n, arr in imgs.items():
        if not names or n in names:
            weapons.write_sockets(n, [Image.fromarray(arr, "RGBA")], out)
