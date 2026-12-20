"""Round twelve planks (19/12/2026): vanilla's plank craft as a function, then one grain logic per wood.

Vanilla's planks (read with tools/tex8_dump.py): four boards of four rows.  Row 0 of a board is its lit top edge, rows 1 and 2 are the body (three
adjacent tones in short runs), row 3 is the dark joint (the three darkest tones), and a board ends in a short dark mark inside the body with a lit
pixel to its right.  End marks never line up from one board to the next.  Seven tones, hard pixels, no speckle.

    wood(name) -> (16, 16, 4) uint8        python tools/tex12_planks.py [--out DIR] [name ...]

Tone index 0 darkest .. 6 lightest (tex5_planks.ramp gives vanilla's ratios with a cool shadow and a warm light).  Each species is a SPEC entry (colour,
layout, end-mark places, per-board offsets, grain style) plus a motif painter that adds the wood's own mark on top: bone knots, thorn bumps, char
checks and ember joints, ghost wisps, wind checks, rime caps, willow bows, mourning streaks.  Run AFTER density.py, finish_p5c/p5d, tex5_planks.py and
court.py (they write the same names); see docs/TOOLS.md.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex5_planks as P5

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"


def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def runs(rng, n, tones, lens, avoid_same=True):
    out = []
    last = None
    while len(out) < n:
        t = int(rng.choice(tones))
        if avoid_same and t == last and len(set(tones)) > 1:
            continue
        out += [t] * int(rng.integers(lens[0], lens[1] + 1))
        last = t
    return out[:n]


def board(rng, S, bo, ends, w=16, h=4):
    """One board, h rows x w: [lit row, body ..., joint] with end marks at `ends` (x positions)."""
    M = S.get("body", 4) + bo
    top = S.get("top", [6, 6, 6, 5])
    t0 = runs(rng, w, top, S.get("toplen", (3, 8)))
    # body rows: the main tone with short runs one tone up or down
    mix = S.get("mix", [0, 0, 1, -1, -1, 1])
    rows = []
    for _ in range(h - 2):
        d = runs(rng, w, mix, S.get("bodylen", (1, 4)), avoid_same=False)
        rows.append([min(5, max(2, M + x)) for x in d])
    # second body row echoes the first for a moment so a streak is 2 rows tall where it appears
    for x in range(w):
        for r in range(1, h - 2):
            if rows[r - 1][x] != M and rng.random() < S.get("echo", .35):
                rows[r][x] = rows[r - 1][x]
    j = runs(rng, w, S.get("joint", [1, 1, 1, 2, 0]), S.get("jointlen", (2, 7)), avoid_same=False)
    a = np.array([t0] + rows + [j], int)
    for x in ends:
        x %= w
        a[0, x] = min(a[0, x], M - 1)
        for r in range(1, min(h - 1, 3)):
            a[r, x] = max(0, M - (1 if S.get("softend") else 2) - (r > 1))
        a[h - 1, x] = 0
        xr = (x + 1) % w
        if S.get("endlit", True):
            a[1, xr] = min(6, M + 1)
    return a


def layout(S, rng):
    ends = S["ends"]
    bos = S.get("bo", [0, 1, -1, 0])
    hs = S.get("hs", [4, 4, 4, 4])
    a = np.vstack([board(rng, S, bos[b], ends[b], h=hs[b]) for b in range(len(hs))])
    bow = S.get("bow")
    if bow:
        a = np.stack([np.roll(a[:, x], bow[x], axis=0) for x in range(16)], axis=1)
    if S.get("kind", "h") == "v":
        a = a.T
    return a


def ramp7(S):
    return [tuple(c) for c in P5.ramp(S["base"], S.get("cool", 1.0), S.get("warm", 1.0), S.get("k", 1.0))]


def at(img, pts, c):
    for x, y in pts:
        img[y % 16, x % 16, :3] = c


# ------------------------------------------------------------------------------------------------------------------------ motifs
def bone(T, img, rp, S):
    """Bone: ivory boards, fine knots (a 2 x 2 ring with a dark eye) and a few marrow pores (one dark pixel with a lit pixel to its right)."""
    ring, eye = rp[3], rp[2]
    for (x, y) in ((11, 1), (4, 9)):
        at(img, [(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)], ring)
        at(img, [(x, y)], eye)
        at(img, [(x + 2, y)], rp[6])
    for (x, y) in ((2, 5), (13, 13)):
        at(img, [(x, y)], rp[2])
        at(img, [(x + 1, y)], rp[6])
    return img


def thorn(T, img, rp, S):
    """Thornwood: dark red boards; each thorn is a small bump in the grain: a dark base pixel pair and a lit tip pixel above it."""
    for (x, y) in ((3, 1), (10, 9), (6, 13)):
        at(img, [(x, y + 1), (x + 1, y + 1)], rp[1])
        at(img, [(x, y)], rp[6])
        at(img, [(x + 1, y)], rp[2])
    return img


def cinder(T, img, rp, S):
    """Cinderwood: charred boards; vertical checks (a dark crack with a lit lip) cut the body, and the joints glow where the fire got in."""
    for (x, y) in ((2, 1), (13, 5), (8, 13), (5, 9)):
        at(img, [(x, y), (x, y + 1)], rp[0])
        at(img, [(x + 1, y)], rp[5])
    hot, mid, dim = hexc("#f0a030"), hexc("#d4601c"), hexc("#8c3418")
    for (x, y) in ((9, 3), (2, 11)):  # an ember in the joint: two pixels, the left one hotter, a dim pixel before it
        img[y, x % 16, :3] = hot
        img[y, (x + 1) % 16, :3] = mid
        img[y, (x - 1) % 16, :3] = dim
    return img


def ghost(T, img, rp, S):
    """Ghostwood: pale cold staves; a wisp of ghostlight leaks from one joint (two teal pixels, one fading)."""
    at(img, [(11, 5)], hexc("#7ce6d2"))
    at(img, [(12, 5)], hexc("#4aa8a8"))
    return img


def dune(T, img, rp, S):
    """Dunecypress: wide sun-bleached boards (5, 5 and 6 rows); each carries one long wind check, a thin line one tone under the body."""
    for (y, x0, n) in ((2, 1, 10), (7, 6, 9), (12, 0, 8)):
        for i in range(n):
            img[y, (x0 + i) % 16, :3] = rp[3]
    for (x, y) in ((11, 2), (15, 7), (8, 12)):
        img[y, x, :3] = rp[2]
    return img


def frost(T, img, rp, S):
    """Frostpine: blue boards with a pine knot (ring) and rime on two lit edges."""
    at(img, [(5, 5), (6, 5), (5, 6), (6, 6)], rp[2])
    at(img, [(5, 5)], rp[1])
    at(img, [(7, 5)], rp[6])
    for (x, y) in ((11, 0), (12, 0)):
        img[y, x, :3] = hexc("#e4f0f6")
    return img


def willow(T, img, rp, S):
    return img


def mourn(T, img, rp, S):
    """Mournwood: violet boards; where a board ends a dark streak runs down one pixel (a tear) with a pale pixel at its foot."""
    for (x, y) in ((6, 1), (12, 5), (2, 13)):
        at(img, [(x, y)], rp[1])
        at(img, [(x, y + 1)], rp[1])
    return img


def rime(T, img, rp, S):
    """Rimewood: slate boards with frost caps: runs of near-white on the lit top row of two boards and one ice crack across a board."""
    for (x, y, n) in ((1, 0, 5), (9, 8, 4)):
        for i in range(n):
            img[y, (x + i) % 16, :3] = hexc("#dcebf5") if i % 4 != 3 else hexc("#b4cde0")
    at(img, [(5, 5), (6, 6), (7, 6)], rp[1])
    return img


def plain(T, img, rp, S):
    return img


def rivets(T, img, rp, S):
    """Crypt boards: iron rivets, a lit pixel above a dark one, set in the body of each stave."""
    for (x, y) in S["rivets"]:
        img[y % 16, x % 16, :3] = (150, 146, 142)
        img[(y + 1) % 16, x % 16, :3] = (52, 50, 54)
    return img


SPEC = {
    "bonewood_planks": dict(base=(210, 196, 160), cool=.3, warm=1.2, k=1.0, ends=[[3], [11], [6], [14]], bo=[0, 1, 0, -1], motif=bone, seed=31, mix=[0, 0, 1, -1, 0], softend=True),
    "thornwood_planks": dict(base=(136, 52, 50), cool=1.2, warm=.8, k=1.0, ends=[[12], [5], [9], [2]], bo=[1, 0, -1, 0], motif=thorn, seed=32),
    "cinderwood_planks": dict(base=(100, 82, 72), cool=.7, warm=1.0, k=1.2, joint=[1, 2, 2, 1, 2], ends=[[6], [13], [2], [10]], bo=[0, -1, 1, 0], motif=cinder, seed=33),
    "ghostwood_planks": dict(base=(164, 160, 188), cool=1.2, warm=.5, k=1.05, ends=[[7], [1], [12], [4]], bo=[0, 1, -1, 0], kind="v", motif=ghost, seed=34),
    "dunecypress_planks": dict(base=(208, 158, 122), cool=.9, warm=1.0, k=1.0, hs=[5, 5, 6], ends=[[10], [3], [13]], bo=[0, 1, -1], motif=dune, seed=35),
    "frostpine_planks": dict(base=(96, 134, 160), cool=1.1, warm=.6, k=1.0, ends=[[4], [12], [8], [1]], bo=[0, 1, 0, -1], motif=frost, seed=36),
    "glasswillow_planks": dict(base=(120, 186, 184), cool=.8, warm=.8, k=1.1, ends=[[9], [2], [13], [6]], bo=[1, 0, 0, -1], motif=willow, seed=37, joint=[2, 2, 1, 2, 2],
                               bow=[0, 0, 1, 1, 1, 1, 0, 0, 0, 0, -1, -1, -1, -1, 0, 0]),
    "mournwood_planks": dict(base=(106, 84, 136), cool=1.3, warm=.6, k=1.0, hs=[3, 5, 4, 4], kind="v", ends=[[2], [9], [5], [13]], bo=[0, -1, 1, 0], motif=mourn, seed=38),
    "rimewood_planks": dict(base=(130, 150, 170), cool=1.0, warm=.5, k=1.15, ends=[[3], [11], [6, 14], [1]], bo=[1, 0, -1, 0], motif=rime, seed=39),
    # decor woods (furniture and salons): Dawn oak is polished and warm, Vesper mahogany is deep and red; boards lie, panels stand
    "decor_oak_boards": dict(base=(148, 98, 52), cool=1.0, warm=1.0, k=1.0, ends=[[4], [11], [7], [1]], bo=[0, 1, -1, 0], motif=plain, seed=41),
    "decor_oak": dict(base=(140, 92, 48), cool=1.0, warm=1.0, k=1.0, hs=[5, 6, 5], kind="v", ends=[[9], [3], [12]], bo=[0, 1, -1], motif=plain, seed=42),
    "decor_mahogany_boards": dict(base=(118, 50, 38), cool=1.2, warm=.8, k=1.0, hs=[5, 5, 6], ends=[[12], [5], [9]], bo=[1, 0, -1], motif=plain, seed=43),
    "decor_mahogany": dict(base=(110, 46, 36), cool=1.2, warm=.8, k=1.0, kind="v", ends=[[2], [10], [6], [13]], bo=[0, -1, 1, 0], motif=plain, seed=44),
    "decor_bark": dict(base=(126, 94, 58), cool=1.2, warm=.9, k=1.0, cols=[2, 3, 2, 2, 3, 2, 2], splits=[(0, 4, 2), (5, 11, 2), (9, 14, 2), (12, 1, 2)], seed=46),
    "salon_plank_rough": dict(base=(124, 100, 72), cool=1.0, warm=.8, k=1.15, hs=[5, 5, 6], ends=[[6], [10], [3]], bo=[0, 1, -1], motif=plain, seed=47,
                              mix=[0, 0, 1, -1, 0], bodylen=(2, 5), echo=.3),
    "crypt_wood": dict(base=(104, 74, 46), cool=1.3, warm=.6, k=1.1, hs=[8, 8], kind="v", ends=[[5], [11]], bo=[0, -1], motif=rivets, seed=45,
                       rivets=[(3, 2), (12, 3), (3, 11), (12, 12)], mix=[0, 0, 1, -1]),
}


def barktones(rng, S):
    """Bark: vertical ridges of 2 or 3 px (lit left pixel, body, dark valley), each ridge drifting one tone up or down in runs of 2 to 6, with a
    few horizontal splits where a plate of bark ends (dark pixel pair, lit pixel under it)."""
    T = np.zeros((16, 16), int)
    cols = S["cols"]
    # ridge edges wander by one pixel in runs of 3 to 7 rows, so the ridges are not ruled lines
    edges = np.cumsum([0] + list(cols))
    drift = [[0] * 16 for _ in cols]
    for k, w in enumerate(cols):
        base = S.get("body", 3) + int(rng.choice([-1, 0, 0, 1]))
        ys = runs(rng, 16, [0, 1, -1, 0, -1], (1, 4), avoid_same=False)
        for y in range(16):
            a = edges[k] + (drift[k - 1][y] if k else 0)
            b = edges[k + 1] + (drift[k][y] if k < len(cols) - 1 else 0)
            b = max(b, a + 2)
            for x in range(a, b):
                t = base + ys[y]
                if x == a:
                    t += 1
                if x == b - 1:
                    t -= 2
                T[y, x % 16] = min(6, max(0, t))
    for (x, y, n) in S.get("splits", []):
        for i in range(n):
            T[y % 16, (x + i) % 16] = max(0, T[y % 16, (x + i) % 16] - 2)
            T[(y + 1) % 16, (x + i) % 16] = min(6, T[(y + 1) % 16, (x + i) % 16] + 1)
    return T


def wood(name):
    S = SPEC[name]
    rng = np.random.default_rng(S["seed"])
    if "cols" in S:
        T = barktones(rng, S)
        rp = ramp7(S)
        img = np.zeros((16, 16, 4), np.uint8)
        for t in range(7):
            img[T == t] = rp[t] + (255,)
        return img
    T = layout(S, rng)
    rp = ramp7(S)
    img = np.zeros((16, 16, 4), np.uint8)
    for t in range(7):
        img[T == t] = rp[t] + (255,)
    if S.get("kind", "h") == "v":
        # the motif painters draw horizontal boards; paint on a transposed canvas then turn it back
        tmp = np.transpose(img, (1, 0, 2)).copy()
        tmp = S["motif"](T.T, tmp, rp, S)
        img = np.transpose(tmp, (1, 0, 2)).copy()
    else:
        img = S["motif"](T, img, rp, S)
    return img


def main():
    a = sys.argv[1:]
    out = BLOCK
    if "--out" in a:
        i = a.index("--out")
        out = Path(a[i + 1])
        del a[i:i + 2]
        out.mkdir(parents=True, exist_ok=True)
    for n in a or list(SPEC):
        Image.fromarray(wood(n)).save(out / f"{n}.png")
        print("wrote", n)


if __name__ == "__main__":
    main()
