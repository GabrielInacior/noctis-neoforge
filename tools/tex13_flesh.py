"""Round thirteen flesh, bone and organic (20/12/2026): the faces of the bone and flesh family that read weaker than vanilla's bone block and netherrack.

Vanilla's bone block is calm: four near tones in vertical bands, nothing else.  The old Noctis bone faces were speckle (bone_mass, marrow_block,
gore_bone) or diagonal hatching (decor_bone, the wolf skull), and the full-block flesh faces had coarse camouflage patches.  Every face below has its
OWN structure, drawn on a tone grid (0 darkest .. 7 lightest, light from the upper left) and painted with a ramp:

    bone_mass       (13d) stacked femurs standing upright: two columns offset half a tile, lobed knuckles with a notch, a lit shaft, a dark joint
    bone_mass_top   (13d) the cut end: four long bones in section (lit rim, spongy ring, marrow cavity), staggered like the side
    marrow_block    (13d) rendered marrow fat: butter body, lit cap and four slow drips of a deeper tone, no cells and no speckle
    decor_bone      (13d) four horizontal bones lashed with two upright sinew cords, a knuckle joint staggered per bone
    gore_bone       (13d) vanilla-style bands (4, 3, 5, 4 px) with one long dried-blood smear and a short drip (used on 1.5 to 3 px bars)
    gore_bone_charred  (13d) the same bands in charcoal with ash-grey lit edges, one jagged crack and one ember
    gore_flesh      (13d) raw meat: wavy diagonal grain of seven fibres in their own reds and one thread of pale fat
    sinew_block_top (13d) the ends of the tendon strands: eight domed bundles packed without a grid, pale gristle cores, dark gaps
    wolf_skull_front / wolf_skull_snout   (13d) the 6 x 6 face the trophy and the totem map (uv 5,4 to 11,10): brow ridges, deep sockets with a dim glint,
                    nasal ridge; the 3 x 3.5 muzzle has bridge, nostrils, jaw and two fangs
    scattered_bones a femur with knuckles, a rib and a vertebra on the ground, each with an outline
    crypt_bones     a heap on dark earth: a skull, a femur and rib arcs
    skull_pile      skulls in three offset rows, each with a lit crown, sockets, nose and teeth
    wolf_skull_plaque  (13d) three flat boards of smoked red-brown timber, staggered butt joints and three bone pegs

    python tools/tex13_flesh.py [--out DIR] [name ...]

Round 13d redrew eleven of these faces (see the list above).  Order: after tex6_flesh.py, tex_organic.py and density.py (they write some of the same names).  Deterministic (seeded).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"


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
MARROWF2 = ["6a3a24", "8c5233", "ad6a40", "cc8650", "e3a566", "f0c283", "f8dba6", "fdefca"]
PLAQ = ["22160e", "33231a", "47332a", "5e4638", "7a5c48", "957259", "ae8c70", "c8a688"]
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


# ---------------------------------------------------------------- round 13d: the eleven faces the critic judged weak
def digits(rows):
    return np.array([[int(c) for c in r] for r in rows])


def bone_mass():
    """Stacked long bones standing upright: two columns of femurs 7 px wide (a dark column on the left of each), a knuckle with two lobes and a notch
    at both ends, a 5 px shaft lit in the middle and shaded on the right, a dark joint where one bone ends and the next begins; the right column is
    the left one shifted half a tile, so the knuckles never line up.  One pore on the shaft.  Vanilla's bone block is plain bands; this is its own."""
    cell = ["11773661", "17663654", "15443443", "11565431"] + ["11676541"] * 8 + ["17663654", "16553554", "11442431", "11111111"]
    assert len(cell) == 16, len(cell)
    c = digits(cell)
    c[7, 4] = 4
    c[8, 4] = 3
    g = np.zeros((16, 16), int)
    g[:, 0:8] = c
    g[:, 8:16] = np.roll(c, 8, 0)
    return paint(g, BONE)


def disc(g, cx, cy, r):
    """One cut long bone: a lit compact rim (7 at the upper left, 3 at the lower right), the spongy ring, a darker marrow cavity."""
    for y in range(16):
        for x in range(16):
            dx = (x + .5 - cx + 8) % 16 - 8
            dy = (y + .5 - cy + 8) % 16 - 8
            d = np.hypot(dx, dy)
            if d > r:
                continue
            lit = -(dx + dy) / (d + 1e-9) * (d / r)
            if d > r - 1.1:
                t = 6 if lit > .45 else (3 if lit < -.45 else 5)
                if lit > .8:
                    t = 7
            elif d > r - 2.3:
                t = 5 if lit > -.2 else 4
            else:
                t = 3 if lit > -.3 else 2
            g[y, x] = t


def bone_mass_top():
    """The cut end of the stack: four long bones in section, staggered like the side (two across), each a lit rim, spongy ring and marrow cavity
    on a dark packed fill."""
    g = np.full((16, 16), 1, int)
    for cx, cy in ((4, 4), (12, 4), (0, 12), (8, 12)):
        disc(g, cx, cy, 3.9)
    g[g == 1] = 2
    return paint(g, BONE)



def marrow_block():
    """Rendered marrow fat: a pale butter body in two near tones, a lit cap at the top edge of the tile and four slow drips of a deeper tone with a lit left
    edge and a rounded tip (different widths and lengths, none reaches the seam), so the tile reads as soft melted fat and not as stone cells."""
    g = np.full((16, 16), 5, int)
    cap = [4, 3, 4, 5, 4, 3, 3, 4, 5, 4, 3, 4, 4, 3, 4, 5]          # rows of the lit cap per column
    for x in range(16):
        g[0:cap[x], x] = 6
        g[cap[x] - 1, x] = 7 if cap[x] > 3 else 6
    drips = [(0, 3, 10), (5, 3, 7), (10, 2, 12), (13, 3, 8)]          # x, width, length from the cap
    for x0, w, ln in drips:
        for i in range(w):
            x = (x0 + i) % 16
            y1 = cap[x] + ln - (2 if i in (0, w - 1) and w > 2 else 0)
            for y in range(cap[x] - 1, min(y1, 15)):
                g[y, x] = 3 if i == w - 1 else (4 if i > 0 else 5)
            if i == 0:
                for y in range(cap[x] + 1, min(y1, 15) - 1):
                    g[y, x] = 6
    return paint(g, MARROWF2, None)



def decor_bone():
    """Bone staves lashed together: four horizontal bones (3 px: lit, body, shade; 1 px dark joint under each) with a knuckle where one bone ends
    and the next begins (a lit bulge and a dark notch, staggered per row) and two upright cords of sinew."""
    g = np.zeros((16, 16), int)
    joints = [7, 15, 8, 0]
    for r in range(4):
        y0 = r * 4
        g[y0] = 6
        g[y0 + 1] = 5
        g[y0 + 2] = 4
        g[y0 + 3] = 1
        jx = joints[r]
        g[y0:y0 + 3, jx] = 1
        for dx in (-1, 1):
            xx = (jx + dx) % 16
            g[y0, xx] = 7 if dx < 0 else 5
            g[y0 + 2, xx] = 3
        g[y0, jx] = 1
    for x0 in (3, 11):
        for y in range(16):
            g[y, x0] = 100 if g[y, x0] != 1 or y % 4 != 3 else 101
            g[y, x0 + 1] = 101
        for y in (1, 9):
            g[y, x0] = 102
    return paint(g, DECOR, {100: "a98458", 101: "6e5233", 102: "c9a574"})


def gore_bone():
    """Bone bars (1.5 to 3 px wide, auto uv): bands like vanilla bone block (lit edge, body, shade) in widths 4, 3, 5, 4, ONE long smear of dried
    blood with a drip and one short drip on the first band; no pores, no speckle."""
    g = np.zeros((16, 16), int)
    bands = [(0, 4), (4, 3), (7, 5), (12, 4)]
    for x0, w in bands:
        for i in range(w):
            g[:, x0 + i] = 6 if i == 0 else (4 if i == w - 1 else 5)
    # dried blood: smear down the body of the third band, ending in a drip; plus a drip on the first
    for y in range(3, 11):
        g[y, 8] = 100
        if y < 8:
            g[y, 9] = 101 if y > 4 else 100
    g[11, 8] = 101
    g[12, 8] = 101
    g[6, 1] = 100; g[7, 1] = 100; g[8, 1] = 101
    return paint(g, GORE, {100: "8e4a42", 101: "6a332e"})


def gore_bone_charred():
    """Burnt bone: the same four bands as gore_bone in charcoal (ash-grey lit edge, body, shade), calm, and one jagged crack with a single ember."""
    g = np.zeros((16, 16), int)
    bands = [(0, 4), (4, 3), (7, 5), (12, 4)]
    for x0, w in bands:
        for i in range(w):
            g[:, x0 + i] = 4 if i == 0 else (1 if i == w - 1 else 2)
    for x, y in ((9, 4), (9, 5), (10, 6), (10, 7), (9, 8), (9, 9)):
        g[y, x] = 0
    g[6, 10] = 100
    return paint(g, SOOT, {100: "c9602a"})


def gore_flesh():
    """Raw meat: grain running down-right (it wraps) with a gentle wave, seven fibres 1 to 3 px wide each in its own red (lit edge, shaded edge),
    a low frequency tone drift and one thread of pale fat along the grain.  flesh_block is lumps and sinew_block vertical strands; this is grain."""
    g = np.zeros((16, 16), int)
    widths = [3, 2, 3, 2, 2, 3, 1]
    tones = [4, 3, 5, 3, 4, 3, 2]
    fib = np.zeros(16, int)
    u0 = 0
    for k, (w, t) in enumerate(zip(widths, tones)):
        fib[u0:u0 + w] = k
        u0 += w
    for y in range(16):
        for x in range(16):
            wp = int(round(1.6 * np.sin(2 * np.pi * (x + 2 * y) / 16.0 + 0.7)))
            u = (x - y + wp) % 16
            k = fib[u]
            t = tones[k]
            if fib[u - 1] != k:
                t += 1
            if fib[(u + 1) % 16] != k:
                t -= 1
            g[y, x] = t
    nz = noise(5, 1.0)
    g[(nz > .55) & (g > 2)] -= 1
    g[(nz < -.6) & (g < 6)] += 1
    for y in range(3, 8):
        g[y, (6 + y + int(round(1.6 * np.sin(2 * np.pi * (6 + y + 2 * y) / 16.0 + 0.7)))) % 16] = 7 if y < 6 else 6
    return paint(np.clip(g, 0, 7), MEAT)


def sinew_block_top():
    """The cut end of a tendon: eight fibre bundles of different sizes packed without a grid (periodic Voronoi), each a dome with a lit upper left, a
    shaded lower right and a pale gristle core, separated by a dark one pixel gap.  Its side is taut vertical strands; this is their ends."""
    sites = [(3, 2), (9, 1), (14, 4), (6, 7), (11, 9), (2, 10), (7, 13), (14, 14)]
    lab, own = voronoi(sites, 1.0, 41, weights=[0, .6, 0, .4, 0, .5, 0, .3])
    s = sutures(lab)
    g = np.zeros((16, 16), int)
    yy, xx = np.mgrid[0:16, 0:16]
    for i, (sx, sy) in enumerate(sites):
        m = lab == i
        dx = (xx - sx + 8) % 16 - 8
        dy = (yy - sy + 8) % 16 - 8
        t = 4 - (dx + dy) / 4.5 - np.clip(own / 3.2 - .55, 0, 1) * 1.5
        g[m] = np.clip(np.round(t), 2, 6).astype(int)[m]
        for ddx, ddy in ((0, 0), (1, 0)):
            if lab[(sy + ddy) % 16, (sx + ddx) % 16] == i:
                g[(sy + ddy) % 16, (sx + ddx) % 16] = 7
    g[s] = 0
    return paint(g, SINEW)


def wolf_skull_front():
    """The 6 x 6 window the trophy and totem map (x5..10, y4..9): lit brow ridges over two deep sockets (a dim cold glint at the bottom of each),
    a lit nasal ridge, cheek bone shaded to the lower right; the snout box hides the lower middle.  The rest of the tile is plain bone."""
    g = np.full((16, 16), 5, int)
    face = [
        [4, 7, 6, 6, 7, 3],
        [5, 100, 7, 6, 100, 4],
        [4, 101, 6, 5, 101, 3],
        [4, 3, 6, 5, 3, 3],
        [3, 4, 5, 5, 4, 2],
        [3, 3, 4, 4, 3, 2],
    ]
    for dy in range(6):
        for dx in range(6):
            g[4 + dy, 5 + dx] = face[dy][dx]
    g[1, 3:13] = 6; g[2, 2:14] = 6
    return paint(g, DECOR, {100: "2a2118", 101: "3b4a55"})


def wolf_skull_snout():
    """The 3 x 3.5 px muzzle (x6..8, y7.5..11): lit bridge, two nostrils split by a septum, the jaw, and two fangs with a gap."""
    g = np.full((16, 16), 5, int)
    face = [
        [6, 7, 5],
        [5, 6, 4],
        [100, 4, 100],
        [6, 5, 4],
        [7, 100, 7],
    ]
    for dy in range(5):
        for dx in range(3):
            g[7 + dy, 6 + dx] = face[dy][dx]
    g[1, 3:13] = 6; g[2, 2:14] = 6
    return paint(g, DECOR, {100: "2a2118"})


def wolf_skull_plaque():
    """The mount board of the trophy: smoked red-brown boards laid flat (5, 5 and 6 px, a dark joint on top of each, lit upper edge, shaded
    lower edge), butt joints staggered, and three bone pegs.  Not the oak of the rest of the town."""
    g = np.zeros((16, 16), int)
    boards = [(0, 5, 6), (5, 5, 12), (10, 6, 2)]
    for y0, h, bx in boards:
        for i in range(h):
            y = y0 + i
            t = 1 if i == 0 else (6 if i == 1 else (3 if i == h - 1 else 4))
            g[y, :] = t if t != 4 else (5 if i == 2 and h == 6 else 4)
        for i in range(1, h):
            g[y0 + i, bx] = 1
            if i == 1:
                g[y0 + i, (bx + 1) % 16] = 7
    for y0, h, bx in boards:
        for k, (dx, l, d) in enumerate(((3, 4, -1), (9, 3, 1))):
            y = y0 + 2 + (k if h == 6 else 0)
            for i in range(l):
                x = (dx + i + bx) % 16
                if g[y, x] in (4, 5):
                    g[y, x] += d
    for x, y in ((4, 2), (11, 7), (4, 12)):
        g[y, x] = 7; g[y, x + 1] = 6; g[y + 1, x] = 5; g[y + 1, x + 1] = 3
    return paint(g, PLAQ)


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
