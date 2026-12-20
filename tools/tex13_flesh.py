"""Round thirteen flesh, bone and organic (20/12/2026): the faces of the bone and flesh family that read weaker than vanilla's bone block and netherrack.

Vanilla's bone block is calm: four near tones in vertical bands, nothing else.  The old Noctis bone faces were speckle (bone_mass, marrow_block,
gore_bone) or diagonal hatching (decor_bone, the wolf skull), and the full-block flesh faces had coarse camouflage patches.  Every face below has its
OWN structure, drawn on a tone grid (0 darkest .. 7 lightest, light from the upper left) and painted with a ramp:

    bone_mass       fused cranial plates (4 to 8 px) with a 1 px zig-zag suture between them, lit upper left edge, shaded lower right edge
    bone_mass_top   the cut face: a two-pixel compact rim around spongy tissue (dark pores in a lit mesh)
    marrow_block    soft marrow: round lumps with a lit crown and a dark seam, no speckle
    decor_bone      herringbone parquet of bone splints (lit edge, body, shade, 1 px gap), two splints of a darker bone
    gore_bone       dirty bone: three calm vertical shafts (vanilla's bands) with a dried-blood run and one pore (used on 1.5 to 3 px bars)
    gore_bone_charred  the same shafts burnt: soot over the lower half, ash on the lit edge, one crack
    gore_flesh      raw muscle: horizontal bands with a lit top edge, a dark crease between them and one pale fat streak
    sinew_block_top the cut face of a tendon bundle: four rounded bundles with a lit rim and fibre ends
    wolf_skull_front / wolf_skull_snout   the 6 x 6 face the trophy and the totem map (uv 5,4 to 11,10), with brow, sockets and blue glints
    scattered_bones a femur with knuckles, a rib and a vertebra on the ground, each with an outline
    crypt_bones     a heap on dark earth: a skull, a femur and rib arcs
    skull_pile      skulls in three offset rows, each with a lit crown, sockets, nose and teeth
    wolf_skull_plaque  three standing boards of dark oak with a hewn lit edge

    python tools/tex13_flesh.py [--out DIR] [name ...]

Order: after tex6_flesh.py, tex_organic.py and density.py (they write some of the same names).  Deterministic (seeded).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"
OUT = {}


def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def paint(g, ramp, special=None):
    """g: int array, -1 = transparent; ramp: list of hex; special: {code: hex} for codes >= 100."""
    a = np.zeros((16, 16, 4), np.uint8)
    for y in range(16):
        for x in range(16):
            v = int(g[y, x])
            if v < 0:
                continue
            c = hexc(special[v]) if special and v in special else hexc(ramp[v])
            a[y, x] = (*c, 255)
    return a


def from_rows(rows, legend):
    """rows: 16 strings of 16 chars; legend maps a char to a code ('.' = transparent)."""
    g = np.full((16, 16), -1, int)
    for y, r in enumerate(rows):
        assert len(r) == 16, (y, r)
        for x, ch in enumerate(r):
            if ch != ".":
                g[y, x] = legend[ch]
    assert len(rows) == 16
    return g


def wrap(a, dy, dx):
    return np.roll(np.roll(a, dy, 0), dx, 1)


# ---------------------------------------------------------------- tone rampsRAMPS
BONE = ["4a4234", "675d4a", "857a60", "a09473", "b8ab88", "cdc19d", "e1d7b6", "efe7cb"]
MARROW = ["8c7852", "a08a5e", "b39b6c", "c6ac79", "d6bb86", "e4cb96", "f0daa8", "f8e8bd"]
DECOR = ["5f523b", "8d7b5c", "a99a74", "bcab85", "c9b992", "d6c8a2", "e2d5b0", "f0e6c6"]
GORE = ["5f5240", "86795f", "a19478", "b8aa8a", "c9bc9b", "d8cbab", "e9ddbf", "f5ecd2"]
SOOT = ["211f1d", "332f2b", "4a443d", "685f53", "8a7f6e", "a89c87", "c4b9a2", "dcd2bb"]
MEAT = ["4a1218", "6e191e", "861a20", "9b252b", "b2373b", "c8514f", "d0766d", "e29a90"]
SINEW = ["4c2a30", "6b3a3f", "84494e", "965356", "a55e5f", "b26161", "c56e6b", "d8918a"]


# ---------------------------------------------------------------- helpers
def torus_dist(x, y, sx, sy):
    dx = (x - sx + 8) % 16 - 8
    dy = (y - sy + 8) % 16 - 8
    return dx, dy


def noise(seed, amp, freqs=((1, 2), (2, 1), (2, 3), (3, 2))):
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0, 2 * np.pi, len(freqs))
    yy, xx = np.mgrid[0:16, 0:16]
    n = np.zeros((16, 16))
    for (fx, fy), p in zip(freqs, ph):
        n += np.sin(2 * np.pi * (fx * xx + fy * yy) / 16 + p)
    return n / len(freqs) * amp


def voronoi(sites, amp, seed, weights=None, ay=1.0):
    """Periodic Voronoi labels with a noise term on the distances so borders zig-zag; returns (label, dist to own site)."""
    yy, xx = np.mgrid[0:16, 0:16]
    nz = noise(seed, amp)
    best = np.full((16, 16), 1e9)
    lab = np.zeros((16, 16), int)
    own = np.zeros((16, 16))
    for i, (sx, sy) in enumerate(sites):
        dx = (xx - sx + 8) % 16 - 8
        dy = (yy - sy + 8) % 16 - 8
        d = np.hypot(dx, dy * ay) + (weights[i] if weights else 0)
        d = d + nz * (1 + (i % 3) * .3)
        m = d < best
        best[m] = d[m]
        lab[m] = i
        own[m] = np.hypot(dx, dy * ay)[m]
    return lab, own


def sutures(lab):
    """1 px line on the plate that has a different label at its left or upper neighbour (periodic)."""
    s = (lab != np.roll(lab, 1, 1)) | (lab != np.roll(lab, 1, 0))
    return s


# ---------------------------------------------------------------- bone_mass
def crackle(seed, sites, amp, tones=(5, 6), ay=1.0, sut=4):
    """Aged ivory: flat plates in two near tones and a one pixel ragged suture (tone `sut`) between them; the pixel after a suture is lit."""
    lab, own = voronoi(sites, amp, seed, ay=ay)
    s = sutures(lab)
    g = np.zeros((16, 16), int)
    for i in range(len(sites)):
        g[lab == i] = tones[i % 2]
    up, lf = wrap(s, 1, 0), wrap(s, 0, 1)
    g[(up | lf) & ~s & (g == 5)] = 6
    g[s] = sut
    return g


def bone_mass():
    """Cut ivory with long ragged sutures: three tall plates (ay .4 makes the cells run vertically like the shafts of vanilla's bone block), two near
    tones, one pixel suture a tone below the body."""
    g = crackle(11, [(2, 8), (8, 3), (13, 12)], 1.1, ay=.4)
    return paint(g, BONE)


def bone_mass_top():
    """The cut face: the same ivory with the sutures running across (ay 2.4), a lit one pixel rim and a ring one tone below the body inside it."""
    g = crackle(6, [(8, 2), (3, 8), (12, 13)], 1.8, ay=2.4)
    yy, xx = np.mgrid[0:16, 0:16]
    edge = np.minimum(np.minimum(xx, 15 - xx), np.minimum(yy, 15 - yy))
    g[edge == 0] = 6
    g[(edge == 0) & ((xx == 15) | (yy == 15))] = 4
    g[edge == 1] = 4
    return paint(g, BONE)


# ---------------------------------------------------------------- marrow_block
def marrow_block():
    """Marbled marrow: five wavy ribbons (lit top row, two body rows, a shaded row) whose waves differ in phase and height, so the block reads as
    soft butter-yellow fat and not as stone cells; one pale ribbon and one dull one break the rhythm."""
    g = np.zeros((16, 16), int)
    phases = [0.0, 1.9, 3.6, 5.1, 2.7]
    amps = [1.3, 1.7, 1.2, 1.6, 1.4]
    ks = [1, 2, 1, 1, 2]
    base = [5, 4, 5, 4, 5]
    for i in range(5):
        y0 = i * 16 / 5.0
        for x in range(16):
            yc = y0 + amps[i] * np.sin(2 * np.pi * ks[i] * x / 16.0 + phases[i])
            for dy in range(-1, 5):
                y = int(round(yc)) + dy
                t = {-1: 3, 0: base[i] + 1, 1: base[i], 2: base[i], 3: base[i] - 1, 4: 3}[dy]
                g[y % 16, x] = t
    return paint(g, MARROW)


# ---------------------------------------------------------------- decor_bone
def decor_bone(seed=7):
    """Herringbone splints: u runs along the diagonal; a splint is 6 px of band (lit, body, body, body, shade) plus a 1 px gap."""
    g = np.zeros((16, 16), int)
    dark = {(0, 1), (1, 2)}          # two splints are an older bone
    for y in range(16):
        for x in range(16):
            half = 0 if x < 8 else 1
            u = (y + x) if half == 0 else (y + 15 - x)
            k = u % 7
            band = u // 7
            tone = {0: 6, 1: 5, 2: 5, 3: 5, 4: 4, 5: 3, 6: 1}[k]
            if (half, band % 3) in dark and 0 < k < 6:
                tone -= 1
            g[y, x] = tone
    return paint(g, DECOR)


# ---------------------------------------------------------------- gore_bone
def shafts(widths, tones, gap_every=None):
    g = np.zeros((16, 16), int)
    x = 0
    for w, t in zip(widths, tones):
        for i in range(w):
            col = x + i
            if col >= 16:
                break
            g[:, col] = t[min(i, len(t) - 1)] if isinstance(t, (list, tuple)) else t
        x += w
    return g


def gore_bone(seed=4):
    """Dirty bone for thin bars (1.5 to 3 px, automatic uv): a calm body with long fine streaks, lit ones and shaded ones, never a patch; one dried blood run."""
    rng = np.random.default_rng(seed)
    g = np.full((16, 16), 5, int)
    cols = [1, 4, 6, 9, 11, 14]
    for i, x in enumerate(cols):
        y0 = int(rng.integers(0, 16))
        l = int(rng.integers(7, 11))
        for k in range(l):
            g[(y0 + k) % 16, x] = 6 if i % 2 == 0 else 4
    for x, y0, l in ((2, 9, 4), (8, 2, 3), (13, 6, 4)):
        for k in range(l):
            g[(y0 + k) % 16, x] = 4
    g[:, 0] = 6
    g[:, 15] = 4
    g[3:6, 7] = 100
    g[6, 7] = 101
    g[12, 10] = 2
    return paint(g, GORE, {100: "8e5a4c", 101: "6f3f36"})


def gore_bone_charred(seed=4):
    """The same three shafts burnt where the fire sat: a band of soot across the middle of the tile (so the tile repeats without a seam), two tones
    darker with a ragged one pixel edge, ash (one tone lighter) on the lit edge of each shaft above and below it, and one crack through the soot."""
    g = np.zeros((16, 16), int)
    g[:, :] = 4
    g[:, 0] = 5
    g[:, 15] = 3
    for x, t in ((3, 3), (6, 5), (9, 3), (12, 5)):
        g[:, x] = t
    top = [4, 5, 4, 3, 4, 5, 4, 4, 3, 4, 5, 4, 3, 4, 4, 3]       # first soot row per column
    bot = [12, 11, 12, 12, 13, 12, 11, 12, 12, 13, 12, 11, 12, 12, 13, 12]
    for x in range(16):
        for y in range(16):
            if top[x] <= y < bot[x]:
                g[y, x] -= 2
                if top[x] + 2 <= y < bot[x] - 1:
                    g[y, x] -= 1
            elif x in (0, 6, 12):
                g[y, x] += 1
    g = np.clip(g, 0, 7)
    for y, x in ((6, 4), (7, 4), (8, 5), (9, 5), (10, 5)):
        g[y, x] = 0
    return paint(g, SOOT)


# ---------------------------------------------------------------- gore_flesh
def gore_flesh(seed=6):
    rng = np.random.default_rng(seed)
    g = np.zeros((16, 16), int)
    bands = [(0, 4), (4, 4), (8, 3), (11, 5)]          # horizontal muscle bands (start, rows)
    base = [4, 3, 4, 3]
    for (y0, h), b in zip(bands, base):
        for i in range(h):
            y = y0 + i
            for x in range(16):
                t = b
                if i == 0:
                    t = b + 1
                elif i == h - 1:
                    t = 1 if h > 3 else 2
                g[y, x] = t
    # fibres: short runs one tone off along the row
    for y in range(16):
        if g[y, 0] in (1, 2):
            continue
        x = int(rng.integers(0, 16))
        for _ in range(3):
            l = int(rng.integers(3, 6))
            d = int(rng.choice([-1, 1]))
            for i in range(l):
                xx = (x + i) % 16
                if g[y, xx] > 2:
                    g[y, xx] = np.clip(g[y, xx] + d, 3, 6)
            x = (x + int(rng.integers(5, 9))) % 16
    # a pale fat streak and one gristle fleck
    for i in range(7):
        g[6 + (i // 3), 3 + i] = 7 if i % 2 == 0 else 6
    return paint(g, MEAT)


# ---------------------------------------------------------------- sinew_block_top
def sinew_block_top():
    """The cut end of a wound tendon: octagonal growth rings like a log top (a pale core, rings of two tones split by a thread line one tone down),
    lit upper left, shaded lower right, inside a lit rim."""
    g = np.zeros((16, 16), int)
    for y in range(16):
        for x in range(16):
            dx, dy = x - 7.5, y - 7.5
            d = max(abs(dx), abs(dy), (abs(dx) + abs(dy)) * .75)
            if d < 1.8:
                base = 5
            elif d < 3.3:
                base = 4
            elif d < 4.3:
                base = 3
            elif d < 5.6:
                base = 5
            elif d < 6.6:
                base = 3
            else:
                base = 4
            lit, sh = dx + dy < -.8, dx + dy > .8
            g[y, x] = base + (1 if lit and base > 2 else (-1 if sh and base > 2 else 0))
    ar = np.arange(16)
    edge = np.minimum(np.minimum(ar[None, :], 15 - ar[None, :]), np.minimum(ar[:, None], 15 - ar[:, None]))
    g[edge == 0] = 6
    g[(edge == 0) & ((ar[None, :] == 15) | (ar[:, None] == 15))] = 3
    return paint(np.clip(g, 0, 7), SINEW)


# ---------------------------------------------------------------- hand-drawn sprites
def wolf_skull_front():
    """Fills the whole tile with skull bone; the trophy maps x5..11 y4..10, the totem x5..11 y4..8 (a 6 x 6 face, brow at the top)."""
    rows = [
        "5555555555555555",
        "5555555555555555",
        "5566666666666655",
        "5666777777776665",
        "5667777777777665",   # y=4 brow ridge
        "5664LL4554LL4665",   # y=5 sockets
        "5664DD4554DD4665",   # y=6
        "5554444444444555",   # y=7
        "5553444334443555",   # y=8
        "5553344334433555",   # y=9
        "5444444444444455",
        "5444444444444455",
        "5544444444444455",
        "5544444444444455",
        "5544444444444455",
        "5544444444444455",
    ]
    lg = {"5": 5, "6": 6, "7": 7, "4": 4, "3": 3, "L": 101, "D": 100}
    # the face is the 6 x 6 window at x5..10, y4..9: put it in the middle of the rows above
    rows = [r[:16] for r in rows]
    return paint(from_rows(rows, lg), DECOR, {100: "2e261c", 101: "7fd0ff"})


def wolf_skull_snout():
    """Trophy maps x6..9, y7.5..11; totem x6..9, y7.5..10."""
    rows = [
        "5555555555555555",
        "5555555555555555",
        "5566666666666655",
        "5666777777776665",
        "5667777777777665",
        "5664444444444665",
        "5664444444444665",
        "5554777777444555",   # y=7 lit nose bridge (x6..9)
        "55544DD44444 555".replace(" ", "4"),
        "5554677776444555",
        "5554734374444555",
        "5554444444444555",
        "5544444444444455",
        "5544444444444455",
        "5544444444444455",
        "5544444444444455",
    ]
    lg = {"5": 5, "6": 6, "7": 7, "4": 4, "3": 3, "D": 100}
    return paint(from_rows(rows, lg), DECOR, {100: "2e261c"})


# ---------------------------------------------------------------- sprites on a canvas
SKULL = [
    ".LLLLL.",
    "LBBBBBS",
    "LDDBDDS",
    "LBBDBBS",
    ".BBBBS.",
    ".SDSDS.",
]
FEMUR = [
    "LL.........LL",
    "LBLLLLLLLLLBS",
    "LBSSSSSSSSSSS",
    "SS.........SS",
]
RIB = [
    "..LBB.",
    ".LB...",
    "LB....",
    "LB....",
    "LS....",
    ".LS...",
    "..SSB.",
]
BONE_L = {"L": 7, "B": 6, "S": 4, "D": 2}


def stamp(g, spr, x0, y0, legend=BONE_L, wrapx=True):
    for dy, r in enumerate(spr):
        for dx, ch in enumerate(r):
            if ch == ".":
                continue
            y = y0 + dy
            x = x0 + dx
            if y > 15 or y < 0:
                continue
            g[y, x % 16 if wrapx else x] = legend[ch]


def scattered_bones():
    g = np.full((16, 16), -1, int)
    stamp(g, FEMUR, 1, 1, wrapx=False)
    stamp(g, SKULL, 8, 8, wrapx=False)
    stamp(g, RIB, 2, 8, wrapx=False)
    for x, y in ((6, 13), (7, 13), (13, 3), (13, 4)):          # two splinters
        g[y, x] = 6 if x % 2 else 4
    # ground shadow: an empty pixel under or right of a bone pixel
    solid = g >= 0
    sh = (~solid) & (np.roll(solid, 1, 0) | np.roll(solid, 1, 1))
    sh[0, :] &= False
    g[sh] = 100
    return paint(g, BONE_PAL, {100: "3a2f22"})


BONE_PAL = ["4a4030", "5b4d38", "665a45", "857a62", "a39678", "c8bc9c", "e4dabe", "fbf6e6"]


def scattered_rgba():
    arr = scattered_bones()
    sh = (arr[..., :3] == np.array(hexc("3a2f22"))).all(-1)
    arr[sh, 3] = 110
    return arr


CRYPT = ["0e0b09", "1b1612", "2c251d", "4a4034", "786b56", "a89b7f", "cdbf9f", "efe5c8"]


def crypt_bones():
    """A heap on dark earth: a skull, a femur and a rib.  Dark ground is two flat tones (no speckle), bones are lit upper left and shaded lower right."""
    g = np.full((16, 16), 1, int)
    g[0, :] = 0
    stamp(g, RIB, 0, 0, wrapx=False)
    stamp(g, SKULL, 9, 1, wrapx=False)
    stamp(g, FEMUR, 1, 8, wrapx=False)
    stamp(g, SKULL, 3, 12, wrapx=False)        # a second skull, only the crown shows above the floor edge
    stamp(g, RIB[::-1], 10, 10, wrapx=False)
    return paint(g, CRYPT)


def skull_pile():
    """Three offset rows of skulls (7 x 5 visible, the jaw is under the row below), dark gaps, the odd skull one tone older."""
    g = np.full((16, 16), 0, int)
    old = {(0, 8), (1, 4), (2, 12), (2, 4)}
    for row in range(3):
        y0 = row * 5
        for k in range(2):
            x0 = (k * 8 + (4 if row == 1 else 0)) % 16
            spr = SKULL[:5]
            for dy, r in enumerate(spr):
                for dx, ch in enumerate(r):
                    if ch == ".":
                        continue
                    t = BONE_L[ch]
                    if (row, (k * 8 + (4 if row == 1 else 0))) in old and ch != "D":
                        t -= 1
                    g[y0 + dy, (x0 + dx) % 16] = t
    g[15, :] = 0
    return paint(g, SKULLP)


SKULLP = ["0f0c09", "2c241b", "4e4333", "7a6c52", "a99a78", "c9ba94", "e0d3ae", "f2e9c9"]


def wolf_skull_plaque():
    """Standing boards of dark oak (5, 6, 5 px) with a lit left edge, a dark joint, a few short grain runs one tone off and one chip per board end."""
    g = np.zeros((16, 16), int)
    bounds = [(0, 5), (5, 6), (11, 5)]
    for bi, (x0, w) in enumerate(bounds):
        for i in range(w):
            x = x0 + i
            t = 4
            if i == 0:
                t = 1               # joint
            elif i == 1:
                t = 5               # lit hewn edge
            elif i == w - 1:
                t = 3
            g[:, x] = t
    runs = [(3, 3, 3), (3, 9, 2), (7, 2, 4), (8, 11, 3), (12, 4, 3), (13, 10, 4)]
    for x, y, l in runs:
        for i in range(l):
            if g[(y + i) % 16, x] == 4:
                g[(y + i) % 16, x] = 3
    for x, y in ((3, 6), (9, 13), (13, 1)):      # chips: a lit pixel under a dark one
        g[y, x] = 2
        g[y + 1, x] = 5
    return paint(g, DARKOAK)


DARKOAK = ["2a1a10", "3b2616", "52361f", "6b4a2d", "845d39", "a0764a", "b88c5a", "cfa46e"]


TEX = {
    "bone_mass": bone_mass, "bone_mass_top": bone_mass_top, "marrow_block": marrow_block, "decor_bone": decor_bone,
    "gore_bone": gore_bone, "gore_bone_charred": gore_bone_charred, "gore_flesh": gore_flesh, "sinew_block_top": sinew_block_top,
    "wolf_skull_front": wolf_skull_front, "wolf_skull_snout": wolf_skull_snout,
    "scattered_bones": scattered_rgba, "crypt_bones": crypt_bones, "skull_pile": skull_pile, "wolf_skull_plaque": wolf_skull_plaque,
}


def main():
    a = sys.argv[1:]
    out = BLOCK
    if "--out" in a:
        i = a.index("--out")
        out = Path(a[i + 1])
        del a[i:i + 2]
        out.mkdir(parents=True, exist_ok=True)
    names = a or list(TEX)
    for n in names:
        arr = TEX[n]()
        Image.fromarray(arr, "RGBA").save(out / f"{n}.png")
        print("wrote", n)


if __name__ == "__main__":
    main()
