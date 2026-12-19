"""Scythes, sickles, axes and cleavers, round nine (19/12/2026): every head hand-drawn from ASCII, one silhouette and one set of details each.

Round eight drew the scythes as arcs of one generator and the owner saw recolours (crimson and sanguine the same sickle in two reds, gehenite_reaper
and last_night one frame in two blues).  Here each head is its own drawing on vanilla's tool footprint (a one pixel handle on the anti-diagonal whose
outline gives the three pixel stripe, 55 to 80 px in all):

    crimson_scythe   broad crescent, tip down, three teeth on the inner edge, red wraps on the haft
    sanguine_scythe  round ten: a double scythe, point-symmetric: a hooked saw-toothed blade at the top, a second one at the butt facing the other way, an
                     ebony haft with gold bands, blood drops hanging from the teeth (the round-nine long blade was still crimson's hook in a second red)
    reaper_scythe    a rib of bone with knuckle knobs along the back, a vertebra haft
    gehenite_reaper  three crystal prongs rising from the haft, no crescent at all
    last_night       a full crescent moon on the haft, tips up and down, a star at the socket
    carrion_sickle   a short bird beak hook, ragged back, green ooze, a rag wrap and a ring pommel
    skullsplitter    a bearded axe, long bit swept below the haft, a spike behind, rivets
    ripper_cleaver   round ten: a butcher's cleaver, dark iron slab with a bright ground edge, notched teeth, a hanging hole, blood stains, a riveted wood grip
    moonclaw         round ten: a claw rake, four curved talons hanging from a bar (the round-nine three ice prongs rising from the haft were the gehenite reaper's)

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


# ---------------------------------------------------------------------------------------------------------- round ten: three heads redrawn whole
WINE = dict(uvwxy=("#b02848", .3, 1.55))
EBON = dict(zPQTU=("#40303c", .45, 1.7))


def sanguine():
    """Double scythe, point-symmetric about the middle of the haft: the top blade hooks down on the left, the butt blade hooks up on the right."""
    top = {
        (5, 1): "x", (6, 1): "y", (7, 1): "y", (8, 1): "y", (9, 1): "x", (10, 1): "w",
        (3, 2): "w", (4, 2): "x", (5, 2): "x", (6, 2): "x", (7, 2): "w", (8, 2): "w", (9, 2): "v", (10, 2): "v", (11, 2): "u", (12, 2): "Y",
        (2, 3): "x", (3, 3): "w", (5, 3): "v", (7, 3): "v", (9, 3): "u",
        (2, 4): "w", (2, 5): "v", (5, 4): "R", (9, 4): "R",
        (13, 1): "v", (12, 1): "u",
    }
    g = [["."] * 16 for _ in range(16)]
    for i in range(3, 13):                       # the haft on the anti-diagonal x + y = 15
        x, y = i, 15 - i
        g[y][x] = "z" if i % 2 else "P"
    for x, y in ((6, 9), (9, 6)):                # gold bands
        g[y][x] = "Y"
    swap = dict(zip("uvwxy", "yxwvu"))
    for (x, y), ch in top.items():
        g[y][x] = ch
        if ch in swap:
            ch = swap[ch]
        if ch == "R":
            continue
        g[15 - y][15 - x] = ch                   # the butt blade, tones swapped so the light stays on the upper left
    for (x, y), ch in top.items():
        if ch == "R":
            g[y][x] = "R"
    return ["".join(r) for r in g]


ART["sanguine_scythe"] = (sanguine(), None, {**EBON, **WINE}, {})

def curve(p0, p1, p2, w0, wm, w1, n=40):
    """Quadratic centre line with a half-width profile (w0 at the start, wm in the middle, w1 at the end): a mask of 16 x 16 booleans."""
    m = np.zeros((16, 16), bool)
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * p0[0] + 2 * t * (1 - t) * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * t * (1 - t) * p1[1] + t * t * p2[1]
        w = (1 - t) * (1 - t) * w0 + 2 * t * (1 - t) * wm + t * t * w1
        for yy in range(16):
            for xx in range(16):
                if (xx + .5 - x - .5) ** 2 + (yy - y) ** 2 <= max(w, .35) ** 2:
                    m[yy, xx] = True
    return m


def shade(mask, letters):
    """Vanilla-style rim shading: the edge pixels facing the light (an empty neighbour above or to the left) take the lightest letter, those facing away
    (below or to the right) the darkest, the rest the middle ones by their distance from the lit edge.  `letters` is dark to light."""
    n = len(letters)
    g = [["."] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            if not mask[y, x]:
                continue
            up = y == 0 or not mask[y - 1, x]
            lf = x == 0 or not mask[y, x - 1]
            dn = y == 15 or not mask[y + 1, x]
            rt = x == 15 or not mask[y, x + 1]
            k = (n - 1) if (up or lf) else 0 if (dn or rt) else (n // 2)
            if not (up or lf or dn or rt):   # interior: lighter toward the upper left
                k = 2 + (1 if (x + y) % 7 < 2 else 0) - (1 if (x + y) % 5 == 4 else 0)
            g[y][x] = letters[max(0, min(n - 1, k))]
    return g


def head(mask, letters, haft):
    g = shade(mask, letters)
    return ["".join(r) for r in g]


def claw():
    """A hooked glaive: a curved leaf blade bowing to the upper left, with a notch bitten out below it and a small talon spur at its root."""
    blade = curve((9.3, 7.5), (7.5, 2.0), (14.2, 1.0), .6, 2.0, .5)
    spur = curve((10, 8), (13, 8.5), (13.8, 11.4), .6, .6, .4)
    m = blade | spur
    m[6:9, 11:14] &= ~np.pad(np.zeros((3, 3), bool), 0)   # (kept whole)
    rows = shade(m, "klmno")
    for (x, y) in ((11, 4), (12, 3)):
        if rows[y][x] != ".":
            rows[y][x] = "k"          # a fuller scratched down the blade
    return ["".join(r) for r in rows]


ART["moonclaw"] = (claw(), ((3, 13), (9, 8)), {**WOOD, **dict(klmno=("#aebfd8", .38, 1.5))}, {})

ART["ripper_cleaver"] = ((
    "................",
    "................",
    "...aaaaaaaa.....",
    "..cddcccbbba....",
    "..cdcccccbbba...",
    "..cdcZZccbbba...",
    "..ccdZZcccbba...",
    "..cdcccRccbbba..",
    "..deeeeeeeeeb...",
    "...e.W.e.W.e....",
), ((3, 13), (9, 8)), {**WOOD, **dict(abcde=("#6c7688", .38, 1.75))}, {})


def build():
    out = {}
    for n, (rows, hnd, ramps, kw) in ART.items():
        p = {**pal(**ramps), **EXTRA}
        out[n] = L.outlined(L.pad(rows) if hnd is None else make(rows, hnd, **kw), p, .5, lit=1.55)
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
