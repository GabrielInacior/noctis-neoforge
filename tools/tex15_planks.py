"""Round fifteen planks (20/12/2026): twelve woods, each with a structure of its own instead of one recipe in twelve colours.

Round 13b still churned out one board recipe (lit row, body, joint, two end marks) with a single accent per tile; on a 5 x 5 wall the accent became a
lattice (thornwood's wedge, frostpine's dots, ghostwood's bark stripes).  The rule now: the identity of a wood lives in how its BOARDS are made and in
the grain that runs through all of them, never in one isolated mark.  Every tile counts its tones the way vanilla does (see `tex5_planks.ROW`), uses at
most one tone step for any grain mark, and shifts every mark from board to board so no two boards repeat.

    thornwood    boards of 3, 5, 4, 4 rows; every joint is serrated (dark teeth pointing up into the board above, different spacing on each joint) and
                 every board ends in a tapering splinter along the grain; no lit accent at all
    frostpine    boards of 5, 6, 5 rows whose joints are packed with snow (pale in runs, one-pixel drifts climbing into the board), wood stays blue pine
    rimewood     weathered driftwood 3, 5, 3, 5: long hairline checks drift one board to the next, a frost film lies in the checks (never a cap)
    ghostwood    standing staves of 5, 3, 4, 4 px; each stave's grain sways (a one pixel wave, different phase and sense) and fades pale at its butt end
    mournwood    boards 4, 4, 4, 4: water stains of different length hang from the lit edge of every board into its body (the wood is weeping), dark butts
    bonewood     long bones: boards 3, 4, 4, 5 with a pale knuckle swell that breaks the joint at the end of every bone, calm cream body
    decor_oak    two wide boards of 8 rows with the grain bending around two knots (oval rings), a wavy flow in the rest
    decor_mahogany  fine tight grain: every board is six one pixel stripes of two close tones with bevelled butt joints (lit pixel then dark pixel)
    decor_sable  chevron: lacquered V-boards, 4 rows tall, lit upper edge, dark seam, one butt per board at different places
    salon_plank_rough  hewn boards 5, 5, 6 with joints that wander a pixel up and down, ragged lit edges and splintered ends

    python tools/tex15_planks.py [--out DIR] [name ...]

Order: run AFTER tex13_planks.py (same names, this one wins).  Deterministic (seeded).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex13_planks as P13

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"
hexc, tint, ramp7 = P13.hexc, P13.tint, P13.ramp7


class Wood:
    """A 16 x 16 tone grid (0 darkest .. 6 lightest) plus a colour override layer (x, y) -> (rgb, alpha)."""

    def __init__(self, S):
        self.S = S
        self.rng = np.random.default_rng(S["seed"])
        self.T = np.zeros((16, 16), int)
        self.col = {}
        self.rp = ramp7(S)

    def stack(self, profs_ends, **kw):
        """Stack boards (profile letters, end x list) using the crisp row recipe of round 13b."""
        S = dict(self.S)
        S.update(kw)
        rows = [P13.crisp_board(self.rng, S, p, e) for p, e in profs_ends]
        self.T = np.vstack(rows)
        assert self.T.shape == (16, 16), self.T.shape
        return self

    def set(self, x, y, t):
        self.T[y % 16, x % 16] = t

    def run(self, x, y, n, t):
        for i in range(n):
            self.set(x + i, y, t)

    def under(self, x, y, d=1, lo=1):
        """One step under whatever is there (a tone mark, never a spot)."""
        self.T[y % 16, x % 16] = max(lo, self.T[y % 16, x % 16] - d)

    def over(self, x, y, d=1, hi=6):
        self.T[y % 16, x % 16] = min(hi, self.T[y % 16, x % 16] + d)

    def paint(self, x, y, rgb, a):
        self.col[(x % 16, y % 16)] = (rgb, a)

    def image(self):
        img = np.zeros((16, 16, 4), np.uint8)
        for t in range(7):
            img[self.T == t] = self.rp[t] + (255,)
        for (x, y), (rgb, a) in self.col.items():
            img[y, x, :3] = tint(tuple(img[y, x, :3]), rgb, a)
        if self.S.get("kind", "h") == "v":
            img = np.transpose(img, (1, 0, 2)).copy()
        return img


# ---------------------------------------------------------------------------------------------------------------------------------- thornwood
def thornwood(S):
    w = Wood(S)
    w.stack([("LbJ", [12]), ("LbbbJ", [5, 13]), ("LbbJ", [9]), ("LbbJ", [2])], tones={"L": (6, [(5, .12)])}, devk=1.2)
    # thorn splinters run out of every board end along the grain and taper to a point (two dark pixels, then one lighter, one row off at the tip);
    # lengths 2, 3, 4, 3, 4 and alternating direction, so no two match and nothing sits on a joint
    for (x, y, d, n) in ((13, 1, 1, 3), (5, 4, -1, 4), (13, 5, 1, 2), (9, 9, -1, 3), (2, 13, 1, 4)):
        for i in range(n):
            w.set(x + d * (i + 1), y + (1 if i == n - 1 and n > 2 else 0), 2 if i < n - 1 else 3)
    # barbs: single dark pixels hanging from the lit row into the body of the two widest boards, where a branch scar would be
    for (x, y) in ((1, 4), (8, 5), (14, 8)):
        w.under(x, y, 2, lo=1)
    return w


# ---------------------------------------------------------------------------------------------------------------------------------- frostpine
def frostpine(S):
    w = Wood(S)
    w.stack([("LbbbJ", [4]), ("LbbbbJ", [12]), ("LbbbJ", [8])], tones={"L": (6, [(5, .1)])}, devk=1.0)
    snow = hexc("#cfe2ee")
    # snow packed in the joints: long runs with short gaps, different on each joint
    for yj, runs in ((4, ((0, 9), (11, 5))), (10, ((3, 6), (10, 6))), (15, ((0, 3), (4, 8), (13, 3)))):
        for (x0, n) in runs:
            for i in range(n):
                w.paint(x0 + i, yj, snow, .62)
    # long straight pine grain, one tone under the body
    for (x, y, n) in ((1, 2, 6), (9, 3, 5), (3, 8, 7), (11, 7, 4), (0, 13, 5), (8, 12, 7)):
        for i in range(n):
            w.under(x + i, y)
    return w


# ---------------------------------------------------------------------------------------------------------------------------------- rimewood
def rimewood(S):
    w = Wood(S)
    w.stack([("LbJ", [3]), ("LbbbJ", [11]), ("LbJ", [6]), ("LbbbJ", [1])], tones={"L": (6, [(5, .15)])}, devk=1.0)
    # hairline checks that wander: long runs two tones under the body, each board's check starts where the last one ended and a row lower
    for (y, x0, n) in ((2, 3, 7), (6, 9, 7), (8, 2, 5), (12, 8, 8), (13, 1, 4)):
        for i in range(n):
            w.under(x0 + i, y, 2)
    return w


# ---------------------------------------------------------------------------------------------------------------------------------- ghostwood
def ghostwood(S):
    """Standing staves of 5, 3, 4, 4 px whose seams do not run straight: each seam sways a pixel left and right like smoke (its own phase and size), the grain
    follows it, and a stave fades toward the pale end of the ramp where its seam swings away.  Built on the canvas as columns."""
    w = Wood(S)
    rng = w.rng
    T = np.zeros((16, 16), int)
    seams = ((0, 0.0, 1.3), (5, 2.2, 1.0), (8, 4.5, 1.4), (12, 1.0, 1.1))      # x of the seam, phase, amplitude
    off = [[int(round(a * np.sin(2 * np.pi * (y / 16.0) + ph))) for y in range(16)] for (_, ph, a) in seams for _ in [0]]
    for y in range(16):
        edges = sorted((sx + off[i][y]) % 16 for i, (sx, _, _) in enumerate(seams))
        for x in range(16):
            # stave index and distance from its left seam
            left = max([e for e in edges if e <= x] or [edges[-1] - 16])
            d = (x - left) % 16
            T[y, x] = 2 if d == 0 else (6 if d == 1 else 5)
    # grain: a one-step line one pixel in from the right of each stave, wandering with the seam, broken in runs
    for y in range(16):
        edges = sorted((sx + off[i][y]) % 16 for i, (sx, _, _) in enumerate(seams))
        for i, e in enumerate(edges):
            nxt = edges[(i + 1) % 4]
            wd = (nxt - e) % 16
            if wd >= 4 and (y + 3 * i) % 5 != 0:
                T[y, (e + wd - 2) % 16] = 4
            if wd >= 5 and (y + 2 * i) % 7 < 3:
                T[y, (e + 2) % 16] = 4
    w.T = T
    w.rng = rng
    # a fade: a few body pixels on one side of each seam lift to the lit tone, the mist
    mist = hexc("#f4f0ff")
    for y in range(16):
        edges = sorted((sx + off[i][y]) % 16 for i, (sx, _, _) in enumerate(seams))
        for i, e in enumerate(edges):
            if (y + 5 * i) % 16 in (0, 1, 2, 3, 4):
                w.paint(e + 2, y, mist, .3)
                w.paint(e + 3, y, mist, .18)
    return w


# ---------------------------------------------------------------------------------------------------------------------------------- mournwood
def mournwood(S):
    w = Wood(S)
    w.stack([("LbbJ", [3]), ("LbbJ", [10]), ("LbbJ", [6]), ("LbbJ", [13])], tones={"L": (6, [(5, .1)]), "b": (5, [(4, .12)])}, devk=1.0, endlit=False, endd=2)
    # weeping stains: hanging from the lit edge into the body, one tone under, two or three to a board, different lengths, never aligned between boards
    for (y, xs) in ((0, ((2, 2), (10, 3))), (4, ((6, 1), (13, 2))), (8, ((1, 2), (8, 3), (14, 1))), (12, ((4, 3), (11, 2)))):
        for (x, n) in xs:
            for i in range(n):
                w.under(x, y + 1 + i, 1, lo=2)
    return w


# ---------------------------------------------------------------------------------------------------------------------------------- bonewood
def bonewood(S):
    w = Wood(S)
    w.stack([("LbJ", [3]), ("LbbJ", [9]), ("LbbJ", [14]), ("LbbbJ", [6])], tones={"L": (6, [(5, .1)]), "b": (5, [(4, .16)])}, devk=.8, endd=1, endlit=False)
    # every bone ends in a knuckle: a dark notch in the joint and a pale swell two pixels wide on the joint row beside it
    for (x, yj) in ((3, 2), (9, 6), (14, 10), (6, 15)):
        w.set(x - 1, yj, 0)
        w.run(x, yj, 2, 5)
        w.set(x, yj - 1, 6)
    # marrow: one fine slit per bone, two tones under the body
    for (x, y) in ((10, 1), (2, 4), (11, 8), (5, 12)):
        w.under(x, y, 2, lo=2)
        w.under(x + 1, y, 2, lo=2)
    return w


# ---------------------------------------------------------------------------------------------------------------------------------- decor_oak
KNOT = ("..444444..",
        ".43333334.",
        "4321112334",
        "4321012334",
        ".43322334.",
        "..444444..")


KNOTS = (("...44...",
          ".433334.",
          "43211234",
          ".432234.",
          "..4444.."),
         ("..444.",
          ".4224.",
          ".4334.",
          "..44.."))


def decor_oak(S):
    """Two wide boards of eight rows; the grain flows along them in a wave and parts around two knots of different size (a core, a ring, a halo, all within three tones)."""
    w = Wood(S)
    w.stack([("LbbbbbbJ", [13]), ("LbbbbbbJ", [5])], tones={"L": (6, [(5, .1)]), "J": (3, [(2, .25)])}, devk=.6, endlit=False, endd=1)
    knots = ((2, 2, 0), (10, 10, 1))
    for (y0, ph) in ((3, 0), (6, 6), (11, 3), (14, 9)):
        for x in range(16):
            y = y0 + (1 if ((x + ph) // 4) % 2 else 0)
            if any(kx - 1 <= x <= kx + 8 and ky - 1 <= y <= ky + 5 for kx, ky, _ in knots):
                continue
            if x % 7 != 3:
                w.under(x, y, 1)
    for (kx, ky, k) in knots:
        for r, row in enumerate(KNOTS[k]):
            for c, ch in enumerate(row):
                if ch != ".":
                    w.set(kx + c, ky + r, int(ch) + 1 if int(ch) < 4 else 4)
    return w


# ---------------------------------------------------------------------------------------------------------------------------------- decor_mahogany
def decor_mahogany(S):
    """Fine tight grain: each board is a lit bevel, stripes of two close tones with short breaks and a dark groove; a butt is one dark pair, no lit tail."""
    w = Wood(S)
    rng = w.rng
    T = np.zeros((16, 16), int)
    for (y0, h, bx) in ((0, 5, 12), (5, 5, 4), (10, 6, 9)):
        T[y0, :] = 6
        for r in range(1, h - 1):
            base = 5 if r % 2 else 4
            T[y0 + r, :] = base
            for _ in range(1):
                x, n = int(rng.integers(0, 16)), int(rng.integers(3, 7))
                for i in range(n):
                    T[y0 + r, (x + i) % 16] = 4 if base == 5 else 5
        T[y0 + h - 1, :] = 1
        T[y0 + 2, bx] = 3
        T[y0 + 3, bx] = 3
    w.T = T
    return w


# ---------------------------------------------------------------------------------------------------------------------------------- decor_sable
def decor_sable(S):
    """Chevron: lacquered V boards whose arms climb one row for every two pixels (a soft angle, not a dither); lit edge, two body rows, dark seam."""
    w = Wood(S)
    T = np.zeros((16, 16), int)
    for y in range(16):
        for x in range(16):
            d = abs(((x + 8) % 16) - 8) // 2   # 0..4, apex at x = 0
            T[y, x] = (6, 5, 5, 2)[(y - d) % 4]
    for b, (x0, n) in enumerate(((2, 5), (9, 5), (5, 6), (11, 4))):
        for i in range(n):
            x = (x0 + i) % 16
            d = abs(((x + 8) % 16) - 8) // 2
            y = (b * 4 + 2 + d) % 16
            if T[y, x] == 5:
                T[y, x] = 4
    w.T = T
    return w


# ---------------------------------------------------------------------------------------------------------------------------------- salon_plank_rough
def salon_rough(S):
    w = Wood(S)
    w.stack([("LbbbbJ", [6]), ("LbbbJ", [10]), ("LbbbJ", [3])], tones={"L": (6, [(5, .3)])}, gap=(2, 4), devk=1.3)
    T = w.T
    # hewn, not planed: two joints wander one pixel up for a run, the lit row of the next board follows
    for (yj, x0, n) in ((5, 2, 5), (15, 9, 6)):
        for i in range(n):
            x = (x0 + i) % 16
            T[yj, x], T[yj - 1, x] = T[yj - 1, x], T[yj, x]
    # adze strokes: diagonal two pixel cuts a tone under the body, none aligned with the next board
    for (x, y) in ((1, 2), (10, 3), (5, 7), (8, 11)):
        w.under(x, y, 1)
        w.under(x + 1, y + 1, 1)
    return w


SPEC = {
    "thornwood_planks": dict(base=(124, 50, 54), cool=1.3, warm=.2, k=.85, seed=252, build=thornwood),
    "frostpine_planks": dict(base=(104, 144, 172), cool=.9, warm=.6, k=.68, seed=256, build=frostpine),
    "rimewood_planks": dict(base=(150, 160, 172), cool=1.3, warm=.2, k=.62, seed=259, build=rimewood),
    "ghostwood_planks": dict(base=(172, 168, 198), cool=.7, warm=.5, k=.6, seed=254, build=ghostwood),
    "mournwood_planks": dict(base=(116, 92, 148), cool=1.3, warm=.6, k=.9, seed=258, build=mournwood),
    "bonewood_planks": dict(base=(214, 202, 166), cool=-1.0, warm=.6, k=.6, seed=251, build=bonewood),
    "decor_oak": dict(base=(140, 92, 48), cool=1.0, warm=1.0, k=.9, seed=262, build=decor_oak),
    "decor_mahogany": dict(base=(98, 48, 40), cool=1.2, warm=.8, k=1.0, seed=264, build=decor_mahogany),
    "decor_sable": dict(base=(80, 58, 100), cool=1.3, warm=.9, k=1.3, seed=268, build=decor_sable),
    "salon_plank_rough": dict(base=(142, 112, 78), cool=1.0, warm=.8, k=1.0, seed=267, build=salon_rough),
}


def wood(name):
    S = SPEC[name]
    return S["build"](S).image()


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
