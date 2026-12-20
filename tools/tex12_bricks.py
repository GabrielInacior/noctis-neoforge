"""Round twelve, bricks and ashlar (19/12/2026): the *_bricks bases, crypt_stone, frost_tiles, sun_tiles, ossuary_wall and the 13 *_court_ashlar.

Every face is drawn with tools/tex12_kit.py (vanilla's stone-brick craft: 1 px mortar one tone under the body, lit top row and left column,
offset courses, calm body with two-pixel grain) on its own layout, then given one motif of the society that built it.
Run it after court.py, salon.py, finish_lamps.py, tex8_ashlar.py, tex9_tiles.py (it overwrites their output for these names).

    python tools/tex12_bricks.py [--out DIR] [name ...]
"""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex12_kit as K

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"

R3 = [(5, 0, [8, 8]), (5, 4, [8, 8]), (6, 2, [8, 8])]
S2 = [(8, 0, [16]), (8, 0, [8, 8])]

SPECS = {}


def spec(name, **kw):
    SPECS[name] = kw


# ---- bases -------------------------------------------------------------------------------------------------------------------------------



spec("bloodmaw_bricks", base="#6a5a4d", shade="#26190f", light="#c8b8a0", seed=14, mort=0, hl=2, k=1.1,
     courses=[(5, 0, [8, 8]), (5, 5, [6, 10]), (6, 0, [11, 5])],
     stamps=[(5, 1, ["wWw", ".w."], dict(w="#efe6cf", W="#c4b69a")), (12, 8, ["r", "r", "R"], dict(r="#8a2020", R="#5a1010"))])


spec("cinderslate_bricks", base="#403c46", shade="#141218", light="#8a8294", seed=16, mort=0, hl=2, k=1.2,
     courses=[(5, 0, [8, 8]), (6, 3, [8, 8]), (5, 6, [10, 6])],
     px=[(7, 10, "#d4601c"), (8, 10, "#9c3a10"), (12, 15, "#b84c14")])

spec("dawn_bricks", base="#d0c7ae", shade="#7a6e54", light="#fff6dc", seed=17, mort=0, hl=2, k=.95,
     courses=[(5, 0, [8, 8]), (5, 4, [8, 8]), (6, 0, [11, 5])],
     stamps=[(9, 6, ["gGg", "ggG"], dict(g="#ecc050", G="#a87a1c"))])


spec("dunesandstone_bricks", base="#c29a52", shade="#6a4818", light="#f6d898", seed=19, mort=0, hl=2,
     courses=[(5, 0, [8, 8]), (5, 4, [8, 8]), (6, 3, [9, 7])])

spec("frost_bricks", base="#4a5c78", shade="#18223a", light="#d0e4f8", seed=20, mort=0, hl=2, k=1.2,
     courses=[(5, 0, [8, 8]), (6, 4, [8, 8]), (5, 0, [10, 6])],
     stamps=[(3, 1, ["wW", "W."], dict(w="#eaf6ff", W="#9cc0e0")), (10, 7, ["W", "w", "W"], dict(w="#eaf6ff", W="#9cc0e0"))])


spec("gloom_bricks", base="#3a2f42", shade="#0e0614", light="#8870a0", seed=22, mort=0, hl=2, k=1.2,
     courses=[(8, 0, [8, 8]), (8, 4, [8, 8])],
     px=[(5, 4, "#8a6ab0"), (6, 4, "#6a4a90")])

spec("gravemire_bricks", base="#2c362c", shade="#080c08", light="#7c9468", seed=23, mort=0, hl=2, k=1.3,
     courses=[(5, 0, [8, 8]), (5, 4, [8, 8]), (6, 2, [9, 7])],
     stamps=[(6, 4, [".mM.", "mMmm", ".mm."], dict(m="#6f8f42", M="#4a6a2c"))])

spec("gunwarden_bricks", base="#6a5c52", shade="#201812", light="#c4b4a4", seed=24, mort=0, hl=2, k=1.15,
     courses=[(5, 0, [8, 8]), (5, 4, [8, 8]), (6, 1, [6, 10])],
     stamps=[(2, 1, ["oO", "Oo"], dict(o="#e89a3c", O="#a85a1c")), (11, 1, ["oO", "Oo"], dict(o="#e89a3c", O="#a85a1c"))])



spec("lilin_bricks", base="#5a4e78", shade="#180e2e", light="#c4a8f0", seed=27, mort=0, hl=2, k=1.2,
     courses=[(5, 0, [8, 8]), (6, 4, [8, 8]), (5, 2, [9, 7])],
     stamps=[(4, 6, [".p.", "pwp", ".p."], dict(p="#c878f0", w="#f4d8ff"))])


spec("moonhowl_bricks", base="#505572", shade="#141830", light="#b8c8f0", seed=29, mort=0, hl=2, k=1.2,
     courses=[(5, 0, [8, 8]), (5, 4, [8, 8]), (6, 0, [8, 8])],
     stamps=[(10, 5, [".w.", "wWw", ".w."], dict(w="#e8f0ff", W="#ffffff"))])

spec("nightblade_bricks", base="#46454f", shade="#101016", light="#a8a8bc", seed=30, mort=0, hl=2, k=1.2,
     courses=[(5, 0, [8, 8]), (6, 3, [8, 8]), (5, 0, [11, 5])],
     stamps=[(9, 1, ["r..", ".rr", "..r"], dict(r="#c8323c"))])


spec("saltstone_bricks", base="#aaa6a0", shade="#4c4844", light="#f4f2ee", seed=32, mort=0, hl=2, k=.95,
     courses=[(5, 0, [8, 8]), (5, 4, [8, 8]), (6, 0, [16])],
     px=[(5, 2, 6), (11, 8, 6), (3, 13, 6)])


spec("strigoi_bricks", base="#4a4844", shade="#121110", light="#a8a49c", seed=34, mort=0, hl=2, k=1.2,
     courses=[(6, 0, [8, 8]), (5, 5, [8, 8]), (5, 0, [10, 6])],
     stamps=[(2, 0, ["mM.", "mmM"], dict(m="#6c8a4a", M="#456030")), (10, 9, ["Mm", "mm"], dict(m="#6c8a4a", M="#456030"))])

spec("thornhide_bricks", base="#6a5e48", shade="#241a10", light="#c8b090", seed=35, mort=0, hl=2, k=1.1,
     courses=[(5, 0, [8, 8]), (6, 4, [8, 8]), (5, 2, [10, 6])],
     stamps=[(3, 4, ["v", ".v", "..V", "...v"], dict(v="#7aa83e", V="#b8d878"))])



# ---- crypt stone, tiles, ossuary ---------------------------------------------------------------------------------------------------------



# ---- court ashlar: big blocks, each society's own cut and its one motif ------------------------------------------------------------------
A2 = [(8, 0, [8, 8]), (8, 4, [8, 8])]











# ---- round twelve, second pass (critic review, 19/12/2026): rebuilt from the eye notes ---------------------------------------------------
# Rules read off vanilla (stone_bricks, deepslate_tiles, chiseled_stone_bricks, mud_bricks, quartz_bricks): a calm body, a mortar the eye finds at 1:1,
# ONE motif per tile that is carved (a groove a tone or two under the stone with a lit lip) or inlaid in a single hex, never rows of decals.
# No two faces of this family share a course layout.

# arcanum: cut sandstone-like ashlar, a mortar dark enough to read; one teal rune inlaid in a single block and a teal hairline in one joint
spec("arcanum_bricks", base="#c8b98e", shade="#4e4026", light="#f6ecd0", seed=71, mort=0, hl=2, k=1.7, grain=.9,
     courses=[(6, 0, [10, 6]), (5, 5, [6, 10]), (5, 0, [11, 5])],
     carve=[(3, 1, ["o.o", "ooo", ".o.", ".o."], dict(o="#3fa890"))])

# bjorn: field-cut grey-blue stone of unequal blocks (a pack's den wall); two sets of claw gouges across one block
spec("bjorn_bricks", base="#666d78", shade="#242a32", light="#c2cede", seed=72, mort=0, hl=2, k=1.3, grain=.55, hnoise=0, mnoise=0,
     courses=[(5, 0, [7, 9]), (6, 4, [8, 8]), (5, 1, [11, 5])], lit=False,
     carve=[(4, 6, ["o..o..o", ".o..o..", "..o..o.", "...o..o"], dict(o="#8a9ab0"))])

# bloodcoral rock: the same rock as bloodcoral_rock, cut and a shade deeper, with the pits of a coral stone
spec("bloodcoral_rock_bricks", base="#8a4448", shade="#2a0c10", light="#d4909a", seed=73, mort=0, hl=2, k=1.1, grain=.8, hnoise=0, mnoise=0,
     courses=[(5, 0, [6, 10]), (6, 8, [10, 6]), (5, 3, [8, 8])],
     carve=[(2, 2, ["##", "x#"], {}), (12, 1, ["##"], {}), (3, 8, ["##", "#x"], {}), (11, 12, ["##", "x#"], {}), (6, 13, ["#"], {}), (9, 9, ["##"], {})])

# catacomb: blue-black slate in long thin strata, one bone-pale chip
spec("catacomb_slate_bricks", base="#3c4852", shade="#0c1218", light="#92a4b4", seed=74, mort=0, hl=2, k=1.4, grain=.7,
     courses=[(6, 0, [5, 11]), (5, 6, [11, 5]), (5, 2, [8, 8])],
     px=[(11, 9, 6), (12, 9, 5), (11, 10, 5)])

# crypt stone: purple-grey flagstones in two wide courses and a seam crack through one flag
spec("crypt_stone", base="#625a74", shade="#1e1830", light="#bab2d2", seed=75, mort=0, hl=2, k=1.3, grain=.9,
     courses=[(8, 0, [9, 7]), (8, 5, [7, 9])],
     carve=[(3, 2, ["#", ".#", ".#", "..#", "..#"], {})])

# frost tiles: pale ice-blue tiles in running bond with a bevelled face, one frost-fern crack on one tile
spec("frost_tiles", base="#6e8ea8", shade="#1e3248", light="#e8f6ff", seed=76, mort=0, hl=2, k=1.2, grain=.6, inner=1,
     courses=[(8, 0, [8, 8]), (8, 4, [8, 8])],
     carve=[(10, 2, ["w..", ".w.", "..w", "..w"], dict(w="#eaf8ff"))])

# sun tiles: square sand tiles in straight bond, each with a bevelled face; one tile carries an inlaid gold sun
spec("sun_tiles", base="#cdb384", shade="#5e4624", light="#fff0c0", seed=77, mort=0, hl=2, k=1.5, grain=.6, inner=1,
     courses=[(8, 0, [8, 8]), (8, 0, [8, 8])],
     carve=[(1, 1, ["o.o.o", ".ooo.", "ooooo", ".ooo.", "o.o.o"], dict(o="#e8a830"))])

# draugr: burial-cairn stones, big and uneven, cold teal-grey; one carved thorn rune (a drowned king's mark) with a pale ember in it
spec("draugr_bricks", base="#566067", shade="#12181e", light="#aebcc6", seed=78, mort=0, hl=2, k=1.3, grain=.7, hnoise=0, mnoise=0,
     courses=[(5, 0, [12, 4]), (6, 6, [10, 6]), (5, 2, [9, 7])],
     carve=[(3, 1, ["#.", "##", "#.", "##"], {})], px=[(5, 2, "#8fd0d8")])

# gloamstone: dusk-gradient stone, lighter courses at the top fading to the dark at the foot
spec("gloamstone_bricks", base="#6a7296", shade="#202648", light="#c0c8ee", seed=79, mort=0, hl=2, k=1.3, grain=.6, hnoise=0, mnoise=0,
     courses=[(5, 0, [6, 10]), (5, 3, [10, 6]), (6, 8, [6, 10])],
     shift=[(0, 0, 16, 5, 1), (11, 0, 16, 5, -1)])

# hollowstone: the pocketed stone, each course of long blocks has a hollow scooped out of one of them
spec("hollowstone_bricks", base="#788896", shade="#243040", light="#ccd8e6", seed=80, mort=0, hl=2, k=1.3, grain=.4, hnoise=0, mnoise=0,
     courses=[(8, 0, [10, 6]), (8, 5, [6, 10])],
     carve=[(3, 3, ["####", "#xxx", "#xxx"], {}), (9, 11, ["###", "#xx"], {})])

# ivorite: polished ivory slabs with a chamfered face, fine crack
spec("ivorite_bricks", base="#d8cfb0", shade="#5e5236", light="#fffbe6", seed=81, mort=0, hl=2, k=1.4, grain=.4, hnoise=0, mnoise=0, inner=1,
     courses=[(8, 0, [10, 6]), (8, 5, [6, 10])],
     carve=[(11, 2, ["x", ".x", "x", ".x"], {})])

# mirrorstone: polished pale-blue blocks, a glint of straight sheen on two faces
spec("mirrorstone_bricks", base="#a6b4ca", shade="#34425c", light="#f6faff", seed=82, mort=0, hl=2, k=1.5, grain=.2, hnoise=0, mnoise=0, inner=1,
     courses=[(5, 0, [11, 5]), (6, 3, [8, 8]), (5, 0, [6, 10])],
     px=[(3, 2, 6), (4, 3, 6), (5, 4, 6), (11, 8, 6), (12, 9, 6)])

# rimeslate: slate in thin courses, the top row of every slab frosted
spec("rimeslate_bricks", base="#4a5c72", shade="#16202e", light="#c6dcf0", seed=83, mort=0, hl=3, k=1.2, grain=.55, hnoise=0, mnoise=0,
     courses=[(4, 0, [6, 10]), (4, 7, [10, 6]), (4, 2, [8, 8]), (4, 5, [9, 7])])

# spirestone: tall pale lavender ashlar with a gothic lancet slit in one block
spec("spirestone_bricks", base="#847c9c", shade="#2c2644", light="#dcd4f0", seed=84, mort=0, hl=2, k=1.5, grain=.6, hnoise=0, mnoise=0,
     courses=[(9, 0, [6, 5, 5]), (7, 3, [5, 5, 6])],
     carve=[(2, 2, ["x", "#", "#", "#", "#"], {}), (1, 3, ["."], {})])

# veinrock: near-black maroon courses with one long ember vein worming across three bricks
spec("veinrock_bricks", base="#341a22", shade="#14060c", light="#7c4650", seed=85, mort=0, hl=2, k=1.0, grain=.5, hnoise=0, mnoise=0,
     courses=[(5, 0, [8, 8]), (5, 4, [8, 8]), (6, 2, [8, 8])],
     px=[(6, 1, "#e8503c"), (6, 2, "#e8503c"), (7, 3, "#e8503c"), (7, 4, "#c03228"), (8, 5, "#e8503c"), (9, 6, "#e8503c"), (9, 7, "#c03228"), (10, 8, "#e8503c")])

# vesper: clean burgundy stretchers with one gilt stud set in a joint
spec("vesper_bricks", base="#5a1a2a", shade="#1c0610", light="#9a4458", seed=86, mort=0, hl=2, k=1.3, grain=.55, hnoise=0, mnoise=0,
     courses=[(5, 0, [11, 5]), (6, 6, [11, 5]), (5, 3, [11, 5])],
     px=[(10, 4, "#e8c060"), (11, 4, "#a8842c"), (11, 5, "#e8c060")])

# ---- court ashlar: big blocks of each society's own cut, one emblem carved or inlaid in a single block (the emblem of its court_crest) --------
def court(name, emblem, cols, ex, ey, layout, **kw):
    kw.setdefault("hl", 2)
    kw.setdefault("inner", 1)
    kw.setdefault("grain", .5)
    kw.setdefault("hnoise", 0)
    kw.setdefault("mnoise", 0)
    spec(name, mort=0, courses=layout, carve=[(ex, ey, emblem, cols)], **kw)


TOP_A = [(11, 0, [16]), (5, 0, [7, 9])]      # one long lintel slab over a pair of blocks
TOP_B = [(11, 0, [16]), (5, 4, [10, 6])]
TOP_C = [(11, 0, [16]), (5, 2, [4, 12])]
LOW_A = [(5, 0, [9, 7]), (11, 0, [16])]      # a pair of blocks under one long slab
LOW_B = [(5, 3, [6, 10]), (11, 0, [16])]
LOW_C = [(5, 0, [12, 4]), (11, 0, [16])]

court("arcanum_court_ashlar", ["...#...", "..#x#..", ".#xox#.", "#xooox#", ".#xox#.", "..#x#..", "...#..."], dict(o="#3fa890"),
      4, 2, TOP_A, base="#c8bd9a", shade="#54482c", light="#f6eed2", seed=91, k=1.6)
court("bjorn_court_ashlar", [".oo.oo.", ".oo.oo.", "o.....o", "..ooo..", ".ooooo.", ".ooooo.", "..ooo.."], dict(o="#4a8ad8"),
      4, 7, LOW_B, base="#666d78", shade="#242a32", light="#c2cede", seed=92, k=1.3)
court("dawn_court_ashlar", ["...o...", "...o...", "..ooo..", "ooo#ooo", "..ooo..", "...o...", "...o..."], dict(o="#e8b83a"),
      4, 2, TOP_B, base="#d0c4a0", shade="#665a3c", light="#fff6dc", seed=93, k=1.6)
court("draugr_court_ashlar", ["..###..", ".#xxx#.", "#x...x#", "#x.o.x#", "#x...x#", ".#xxx#.", "..###.."], dict(o="#8fd0d8"),
      4, 7, LOW_C, base="#4c565e", shade="#10161c", light="#aebcc6", seed=94, k=1.4)
court("frost_court_ashlar", ["...o...", ".o.o.o.", "..ooo..", "oooWooo", "..ooo..", ".o.o.o.", "...o..."], dict(o="#bfe6fa", W="#ffffff"),
      4, 2, TOP_C, base="#5a7690", shade="#16263c", light="#e0f2ff", seed=95, k=1.4)
court("gunwarden_court_ashlar", [".o.o.o.", "ooooooo", ".oo#oo.", "oo###oo", ".oo#oo.", "ooooooo", ".o.o.o."], dict(o="#d88a3c"),
      4, 7, LOW_A, base="#76695f", shade="#241c16", light="#cabcb0", seed=96, k=1.3)
court("lilin_court_ashlar", ["..ooo..", ".oo....", "oo..s..", "oo.sss.", "oo..s..", ".oo....", "..ooo.."], dict(o="#c070f0", s="#f4d8ff"),
      4, 2, TOP_A, base="#5a4e7c", shade="#160c2c", light="#c4a8f0", seed=97, k=1.4)
court("moonhowl_court_ashlar", ["..ooo..", ".ooooo.", "oo#oooo", "ooooo#o", "oo#oooo", ".ooooo.", "..ooo.."], dict(o="#dfe8ff"),
      4, 7, LOW_B, base="#52587c", shade="#101430", light="#b8c8f0", seed=98, k=1.4)
court("strigoi_court_ashlar", ["o.o...o.o", "ooxoooxoo", ".ooooooo.", "..o.o.o..", "....o...."], dict(o="#a02a3a"),
      3, 3, TOP_C, base="#52504a", shade="#12110f", light="#aca89e", seed=99, k=1.4)
court("thornhide_court_ashlar", ["#.ooo.#", ".o...o.", "o.....o", "o..#..o", "o.....o", ".o...o.", "#.ooo.#"], dict(o="#7aa83e"),
      4, 7, LOW_A, base="#6a5846", shade="#241608", light="#c8ac90", seed=100, k=1.3)
spec("vesper_court_ashlar", base="#5a1a2a", shade="#1c0610", light="#9a4458", seed=101, mort=0, hl=2, k=1.3, grain=.5, hnoise=0, mnoise=0, inner=1,
     courses=[(16, 0, [16])],
     carve=[(4, 2, ["...#...", "..#N#..", ".#NNN#.", ".#NNN#.", ".#NNN#.", ".#NNN#.", ".#NgN#.", ".#NNN#.", ".#NNN#.", ".#####."],
             dict(N="#1c0810", g="#e8c060"))])


def ossuary():
    """Two rows of skulls (the lower row shifted half a skull) over a dark cavity, a femur between them."""
    pal = dict(b="#dccfa8", m="#b4a47c", s="#8a7a56", v="#2e2014", d="#1c120c", e="#0a0604", l="#f0e6c8")
    sk = [".lbbbb.",
          "bbbbbbm",
          "beebeem",
          "bbbebbm",
          ".bsbsm."]
    bone = [".lb........bb...",
            "lbbbbbbbbbbbbbm.",
            ".mbsmmmmmmmmbm.."]
    rows = [["d"] * 16 for _ in range(16)]
    for (x, y) in ((3, 4), (12, 9), (7, 13), (1, 10), (9, 6)):
        rows[y][x] = "v"

    def put(x0, y0, rr):
        for j, r in enumerate(rr):
            for i, ch in enumerate(r):
                if ch != ".":
                    rows[(y0 + j) % 16][(x0 + i) % 16] = ch

    for x0 in (0, 8):
        put(x0, 1, sk)
    for x0 in (4, 12):
        put(x0, 11, sk)
    put(0, 7, bone)
    a = [[tuple(int(pal[ch][k:k + 2], 16) for k in (1, 3, 5)) for ch in r] for r in rows]
    return K.np.array(a, K.np.uint8)


EMIT = {
    "cinderslate_bricks": [(7, 10, 254), (8, 10, 170), (12, 15, 170)],
    "veinrock_bricks": [(6, 1, 254), (6, 2, 254), (7, 3, 254), (7, 4, 170), (8, 5, 254), (9, 6, 254), (9, 7, 170), (10, 8, 254)],
}


# owner pass (20/12/2026): "the bricks are wider and the joints are closer in tone to the body in Minecraft; Noctis's are too dark".
# Plain brick bases and crypt_stone get vanilla's two courses of 8 rows with wide bricks, and a joint at 0.62 to 0.74 of the body tone.
WIDE = [
    [(8, 0, [16]), (8, 0, [8, 8])],
    [(8, 0, [11, 5]), (8, 0, [5, 11])],
    [(8, 0, [8, 8]), (8, 4, [8, 8])],
]
KEEP_COURSES = {"gloom_bricks"}


def wide_names():
    return sorted(n for n in SPECS if n.endswith("_bricks") or n == "crypt_stone")


def build(name):
    if name == "ossuary_wall":
        return ossuary()
    sp = dict(SPECS[name])
    if name in wide_names():
        i = wide_names().index(name)
        if name not in KEEP_COURSES:
            sp["courses"] = WIDE[i % 3]
        sp["mort"] = 0
        sp["grain"] = min(sp.get("grain", 1.3), 0.35 if lum_of(sp) > 150 else 0.6)
        sp["k"] = min(sp.get("k", 1.0), 0.95 if lum_of(sp) > 110 else 1.1)
        sp["hnoise"] = 0.12
        sp["mnoise"] = 0.15
        sp["mratio"] = sp.get("mratio", 0.74 if lum_of(sp) > 110 else 0.66)
    return K.wall(sp)


def lum_of(sp):
    return K.lum(K.h2c(sp["base"]))


def main():
    a = sys.argv[1:]
    out = BLOCK
    if "--out" in a:
        i = a.index("--out")
        out = Path(a[i + 1])
        del a[i:i + 2]
    out.mkdir(parents=True, exist_ok=True)
    for n in (a or list(SPECS) + ["ossuary_wall"]):
        Image.fromarray(build(n), "RGB").convert("RGBA").save(out / f"{n}.png")
        if n in EMIT:
            import numpy as np
            m = np.zeros((16, 16, 4), np.uint8)
            m[..., 0], m[..., 1] = 120, 10
            for x, y, e in EMIT[n]:
                m[y, x, 3] = e
            Image.fromarray(m).save(out / f"{n}_s.png")


if __name__ == "__main__":
    main()
