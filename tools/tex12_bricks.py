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
spec("arcanum_bricks", base="#c4b994", shade="#5a5038", light="#f4ead0", seed=11, mort=0, hl=2,
     courses=[(5, 0, [8, 8]), (5, 4, [8, 8]), (6, 1, [9, 7])],
     stamps=[(9, 5, [".a.", "aba", ".a."], dict(a="#4fa890", b="#2d6e60"))],
     px=[(2, 11, "#6fb8a0")])

spec("bjorn_bricks", base="#646a73", shade="#262b32", light="#c0ccdc", seed=12, mort=0, hl=2, k=1.15,
     courses=[(5, 0, [5, 6, 5]), (6, 3, [7, 4, 5]), (5, 1, [6, 5, 5])],
     stamps=[(2, 6, [".b.", "bcb", ".b."], dict(b="#4a90d8", c="#2c5c98"))],
     px=[(13, 9, "#4fa890"), (13, 10, "#3a8070")])

spec("bloodcoral_rock_bricks", base="#9c2a34", shade="#2a050c", light="#e07a74", seed=13, mort=0, hl=2, k=1.0,
     courses=[(5, 0, [6, 10]), (6, 8, [10, 6]), (5, 3, [8, 8])],
     px=[(3, 2, 1), (4, 2, 1), (10, 8, 1), (11, 8, 1), (5, 13, 1), (6, 13, 1)])

spec("bloodmaw_bricks", base="#6a5a4d", shade="#26190f", light="#c8b8a0", seed=14, mort=0, hl=2, k=1.1,
     courses=[(5, 0, [8, 8]), (5, 5, [6, 10]), (6, 0, [11, 5])],
     stamps=[(5, 1, ["wWw", ".w."], dict(w="#efe6cf", W="#c4b69a")), (12, 8, ["r", "r", "R"], dict(r="#8a2020", R="#5a1010"))])

spec("catacomb_slate_bricks", base="#3d444c", shade="#14181e", light="#8a98a8", seed=15, mort=0, hl=2, k=1.2,
     courses=[(4, 0, [6, 10]), (4, 3, [9, 7]), (4, 0, [5, 11]), (4, 6, [8, 8])],
     px=[(10, 2, 5), (10, 3, 4)])

spec("cinderslate_bricks", base="#403c46", shade="#141218", light="#8a8294", seed=16, mort=0, hl=2, k=1.2,
     courses=[(5, 0, [8, 8]), (6, 3, [8, 8]), (5, 6, [10, 6])],
     px=[(7, 10, "#d4601c"), (8, 10, "#9c3a10"), (12, 15, "#b84c14")])

spec("dawn_bricks", base="#d0c7ae", shade="#7a6e54", light="#fff6dc", seed=17, mort=0, hl=2, k=.95,
     courses=[(5, 0, [8, 8]), (5, 4, [8, 8]), (6, 0, [11, 5])],
     stamps=[(9, 6, ["gGg", "ggG"], dict(g="#ecc050", G="#a87a1c"))])

spec("draugr_bricks", base="#5a5961", shade="#1c1c22", light="#b4b4c4", seed=18, mort=0, hl=2, k=1.2,
     courses=[(8, 0, [16]), (8, 3, [10, 6])],
     stamps=[(4, 3, ["r", "R"], dict(r="#7a2228", R="#521418"))])

spec("dunesandstone_bricks", base="#c29a52", shade="#6a4818", light="#f6d898", seed=19, mort=0, hl=2,
     courses=[(5, 0, [8, 8]), (5, 4, [8, 8]), (6, 3, [9, 7])])

spec("frost_bricks", base="#4a5c78", shade="#18223a", light="#d0e4f8", seed=20, mort=0, hl=2, k=1.2,
     courses=[(5, 0, [8, 8]), (6, 4, [8, 8]), (5, 0, [10, 6])],
     stamps=[(3, 1, ["wW", "W."], dict(w="#eaf6ff", W="#9cc0e0")), (10, 7, ["W", "w", "W"], dict(w="#eaf6ff", W="#9cc0e0"))])

spec("gloamstone_bricks", base="#6a718f", shade="#222640", light="#c0c8ea", seed=21, mort=0, hl=2,
     courses=[(5, 0, [8, 8]), (5, 4, [8, 8]), (6, 0, [8, 8])])

spec("gloom_bricks", base="#3a2f42", shade="#0e0614", light="#8870a0", seed=22, mort=0, hl=2, k=1.2,
     courses=[(8, 0, [8, 8]), (8, 4, [8, 8])],
     px=[(5, 4, "#8a6ab0"), (6, 4, "#6a4a90")])

spec("gravemire_bricks", base="#2c362c", shade="#080c08", light="#7c9468", seed=23, mort=0, hl=2, k=1.3,
     courses=[(5, 0, [8, 8]), (5, 4, [8, 8]), (6, 2, [9, 7])],
     stamps=[(6, 4, [".mM.", "mMmm", ".mm."], dict(m="#6f8f42", M="#4a6a2c"))])

spec("gunwarden_bricks", base="#6a5c52", shade="#201812", light="#c4b4a4", seed=24, mort=0, hl=2, k=1.15,
     courses=[(5, 0, [8, 8]), (5, 4, [8, 8]), (6, 1, [6, 10])],
     stamps=[(2, 1, ["oO", "Oo"], dict(o="#e89a3c", O="#a85a1c")), (11, 1, ["oO", "Oo"], dict(o="#e89a3c", O="#a85a1c"))])

spec("hollowstone_bricks", base="#7f8a99", shade="#2c3442", light="#d0dae8", seed=25, mort=0, hl=2,
     courses=[(5, 0, [8, 8]), (5, 4, [8, 8]), (6, 2, [8, 8])],
     px=[(3, 2, 0), (4, 2, 1), (12, 8, 0), (11, 9, 1), (6, 12, 0), (7, 12, 1)])

spec("ivorite_bricks", base="#d8d0b0", shade="#6c6040", light="#fffbe0", seed=26, mort=0, hl=2, k=1.2, grain=.8,
     courses=[(8, 0, [16]), (8, 0, [10, 6])],
     px=[(5, 2, 1), (5, 3, 0), (6, 4, 1), (3, 10, 1), (12, 11, 0), (12, 12, 1), (13, 13, 0)])

spec("lilin_bricks", base="#5a4e78", shade="#180e2e", light="#c4a8f0", seed=27, mort=0, hl=2, k=1.2,
     courses=[(5, 0, [8, 8]), (6, 4, [8, 8]), (5, 2, [9, 7])],
     stamps=[(4, 6, [".p.", "pwp", ".p."], dict(p="#c878f0", w="#f4d8ff"))])

spec("mirrorstone_bricks", base="#a8b4c8", shade="#3a465e", light="#f2f8ff", seed=28, mort=0, hl=2, k=1.0, grain=.45,
     courses=[(8, 0, [16]), (8, 0, [9, 7])],
     px=[(3, 2, 6), (4, 3, 6), (5, 4, 6), (3, 3, 5), (11, 10, 6), (12, 11, 6), (13, 12, 6), (11, 11, 5)])

spec("moonhowl_bricks", base="#505572", shade="#141830", light="#b8c8f0", seed=29, mort=0, hl=2, k=1.2,
     courses=[(5, 0, [8, 8]), (5, 4, [8, 8]), (6, 0, [8, 8])],
     stamps=[(10, 5, [".w.", "wWw", ".w."], dict(w="#e8f0ff", W="#ffffff"))])

spec("nightblade_bricks", base="#46454f", shade="#101016", light="#a8a8bc", seed=30, mort=0, hl=2, k=1.2,
     courses=[(5, 0, [8, 8]), (6, 3, [8, 8]), (5, 0, [11, 5])],
     stamps=[(9, 1, ["r..", ".rr", "..r"], dict(r="#c8323c"))])

spec("rimeslate_bricks", base="#46586f", shade="#141e30", light="#a8c4e0", seed=31, mort=0, hl=2, k=1.15,
     courses=[(4, 0, [8, 8]), (4, 4, [8, 8]), (4, 0, [8, 8]), (4, 4, [8, 8])],
     px=[(2, 6, 5), (3, 6, 5), (12, 10, 5), (13, 10, 5)])

spec("saltstone_bricks", base="#aaa6a0", shade="#4c4844", light="#f4f2ee", seed=32, mort=0, hl=2, k=.95,
     courses=[(5, 0, [8, 8]), (5, 4, [8, 8]), (6, 0, [16])],
     px=[(5, 2, 6), (11, 8, 6), (3, 13, 6)])

spec("spirestone_bricks", base="#43365e", shade="#120c24", light="#a090d0", seed=33, mort=0, hl=2, k=1.2,
     courses=[(9, 0, [5, 5, 6]), (7, 3, [6, 5, 5])])

spec("strigoi_bricks", base="#4a4844", shade="#121110", light="#a8a49c", seed=34, mort=0, hl=2, k=1.2,
     courses=[(6, 0, [8, 8]), (5, 5, [8, 8]), (5, 0, [10, 6])],
     stamps=[(2, 0, ["mM.", "mmM"], dict(m="#6c8a4a", M="#456030")), (10, 9, ["Mm", "mm"], dict(m="#6c8a4a", M="#456030"))])

spec("thornhide_bricks", base="#6a5e48", shade="#241a10", light="#c8b090", seed=35, mort=0, hl=2, k=1.1,
     courses=[(5, 0, [8, 8]), (6, 4, [8, 8]), (5, 2, [10, 6])],
     stamps=[(3, 4, ["v", ".v", "..V", "...v"], dict(v="#7aa83e", V="#b8d878"))])

spec("veinrock_bricks", base="#36161e", shade="#1c060c", light="#7a3a44", seed=36, mort=0, hl=2, k=1.2,
     courses=[(5, 0, [8, 8]), (5, 4, [8, 8]), (6, 2, [8, 8])],
     stamps=[(4, 1, ["r", "rR", ".R", ".r"], dict(r="#c04050", R="#7a1a28")), (11, 7, ["R", "r", "Rr"], dict(r="#c04050", R="#7a1a28"))])

spec("vesper_bricks", base="#4a1824", shade="#16040a", light="#7a3040", seed=37, mort=0, hl=2, k=1.05,
     courses=[(5, 0, [11, 5]), (6, 6, [11, 5]), (5, 3, [11, 5])],
     stamps=[(4, 6, ["d", "d", "D"], dict(d="#a03848", D="#c8606c"))])

# ---- crypt stone, tiles, ossuary ---------------------------------------------------------------------------------------------------------
spec("crypt_stone", base="#5e5a6a", shade="#1c1824", light="#b4aec8", seed=41, mort=0, hl=2, k=1.1,
     courses=[(6, 0, [10, 6]), (5, 3, [7, 9]), (5, 0, [8, 8])],
     px=[(3, 2, 0), (4, 3, 1), (4, 4, 0), (5, 5, 1), (11, 8, 0), (10, 9, 1), (11, 10, 0), (12, 12, 1), (13, 13, 0)])

spec("frost_tiles", base="#5c82a4", shade="#1a2c42", light="#e8f6ff", seed=42, mort=0, hl=2, k=1.15,
     courses=[(8, 0, [8, 8]), (8, 0, [8, 8])], btone=[3, 2, 2, 3], inner=1,
     stamps=[(2, 2, ["ww", "w."], dict(w="#f4fbff")), (11, 10, ["w", "w"], dict(w="#e0f2ff")), (10, 3, [".W", "W."], dict(W="#cfe8fa")),
             (3, 12, ["W.", ".W"], dict(W="#cfe8fa"))])

spec("sun_tiles", base="#cdb384", shade="#6e5430", light="#fff0c0", seed=43, mort=0, hl=2, k=1.0,
     courses=[(8, 0, [8, 8]), (8, 0, [8, 8])], btone=[3, 2, 2, 3],
     stamps=[(5, 5, ["..g..", ".gGg.", "gGwGg", ".gGg.", "..g.."], dict(g="#e8a830", G="#f6cc50", w="#fff4b8"))],
     px=[(2, 2, 5), (3, 2, 5), (11, 11, 5), (12, 11, 5)])

# ---- court ashlar: big blocks, each society's own cut and its one motif ------------------------------------------------------------------
A2 = [(8, 0, [8, 8]), (8, 4, [8, 8])]

spec("arcanum_court_ashlar", base="#c8bd9a", shade="#5e5438", light="#f6eed2", seed=51, mort=0, hl=2, k=1.0, panel=True, courses=[(10, 0, [8, 8]), (6, 4, [8, 8])],
     stamps=[(2, 2, ["a.a", "aaa", ".a.", ".a.", ".a."], dict(a="#3f8f7c")), (10, 2, [".a.", "aaa", ".a.", "a.a", "a.a"], dict(a="#3f8f7c")),
             (3, 3, ["b"], dict(b="#8ad0bc"))])

spec("dawn_court_ashlar", base="#d0c7ae", shade="#7a6e54", light="#fff6dc", seed=54, mort=0, hl=2, k=.95, courses=[(8, 0, [8, 8]), (8, 0, [8, 8])], panel=True,
     stamps=[(2, 2, [".g.", "gGg", ".g."], dict(g="#e8b83a", G="#fff0a0")), (10, 10, ["g"], dict(g="#e8b83a")), (13, 3, ["g"], dict(g="#e8b83a"))])

spec("draugr_court_ashlar", base="#505058", shade="#16161c", light="#b4bcd0", seed=55, mort=0, hl=2, k=1.2, courses=[(8, 0, [16]), (8, 5, [10, 6])],
     stamps=[(3, 1, ["d", "d", ".d", ".d", "..d"], dict(d="#1c1c22")), (12, 9, ["f", "ff"], dict(f="#a8c8e8")), (1, 0, ["ff"], dict(f="#a8c8e8"))])

spec("frost_court_ashlar", base="#455870", shade="#101a30", light="#d0e4f8", seed=56, mort=0, hl=2, k=1.2, courses=[(8, 0, [11, 5]), (8, 0, [5, 11])],
     stamps=[(3, 3, ["w", "W", "W"], dict(w="#eaf6ff", W="#9cc0e0")), (9, 11, ["w", "W", "W"], dict(w="#eaf6ff", W="#9cc0e0")), (13, 3, ["w"], dict(w="#eaf6ff"))])

spec("gunwarden_court_ashlar", base="#746966", shade="#26201c", light="#cabcb0", seed=57, mort=0, hl=2, k=1.1,
     courses=[(6, 0, [8, 8]), (3, 0, [16]), (7, 4, [8, 8])],
     stamps=[(0, 6, ["llllllllllllllll", "mmmmmmmmmmmmmmmm", "dddddddddddddddd"], dict(l="#b6b4be", m="#8a8892", d="#3e3c44")),
             (2, 7, ["w"], dict(w="#e8e6ee")), (6, 7, ["w"], dict(w="#e8e6ee")), (10, 7, ["w"], dict(w="#e8e6ee")), (14, 7, ["w"], dict(w="#e8e6ee"))])

spec("moonhowl_court_ashlar", base="#52567a", shade="#121634", light="#b8c8f0", seed=59, mort=0, hl=2, k=1.2, courses=A2, panel=True,
     stamps=[(3, 2, [".ww", "w..", "w..", ".ww"], dict(w="#e8f0ff")), (11, 10, [".w.", "www", ".w."], dict(w="#e8f0ff"))])

spec("strigoi_court_ashlar", base="#4c4a46", shade="#12110f", light="#a8a49c", seed=61, mort=0, hl=2, k=1.2, courses=[(5, 0, [11, 5]), (6, 2, [5, 11]), (5, 0, [8, 8])],
     stamps=[(5, 7, ["r", "r", "R"], dict(r="#8a2030", R="#5a1220")), (12, 0, ["r", "R"], dict(r="#8a2030", R="#5a1220")), (2, 12, ["Rr"], dict(r="#8a2030", R="#5a1220"))])

spec("thornhide_court_ashlar", base="#665444", shade="#241608", light="#c8ac90", seed=62, mort=0, hl=2, k=1.15, courses=A2,
     stamps=[(2, 2, ["v", ".v", "..vV", "...v", "....v"], dict(v="#7aa83e", V="#b8d878")), (5, 1, ["d"], dict(d="#3a2a1a")), (11, 11, ["v", "V"], dict(v="#7aa83e", V="#b8d878"))])

spec("vesper_court_ashlar", base="#4a1824", shade="#16040a", light="#7a3040", seed=63, mort=0, hl=2, k=1.05, courses=[(16, 0, [8, 8])], panel=True,
     stamps=[(0, 3, ["..dd..", ".dddd.", ".dddd.", ".dddd.", ".dddd.", ".dddd.", ".dddd.", ".dddD."], dict(d="#220810", D="#6a2a38")), (8, 3, ["..dd..", ".dddd.", ".dddd.", ".dddd.", ".dddd.", ".dddd.", ".dddd.", ".dddD."], dict(d="#220810", D="#6a2a38"))])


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
    "veinrock_bricks": [(4, 1, 254), (4, 2, 254), (5, 2, 170), (5, 3, 170), (5, 4, 254), (11, 7, 254), (11, 8, 254), (11, 9, 170), (12, 9, 170)],
}


def build(name):
    if name == "ossuary_wall":
        return ossuary()
    return K.wall(SPECS[name])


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
