"""Round sixteen shared helpers (20/12/2026): tileable grain, tone grids and a colour ramp, used by tex16_wood, tex16_stone and tex16_metal.

A texture is a 16 x 16 grid of tone indices (0 darkest .. 6 lightest) plus a ramp of seven colours (`tex13_planks.ramp7`, vanilla's tone spacing) and an optional
per pixel colour overlay.  Everything wraps, so tiles join with no frame.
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


def ramp(base, k=1.0, cool=1.0, warm=1.0):
    return ramp7(dict(base=hexc(base) if isinstance(base, str) else base, cool=cool, warm=warm, k=k))


def runs_row(rng, w, base, devs=((-1, .28), (1, .2), (-2, .04), (2, .03)), lens=(1, 4)):
    """One row of tones: runs of `lens` pixels, each run the base tone or one of the offsets (weights = probability per run)."""
    out = []
    while len(out) < w:
        r, d = rng.random(), 0
        acc = 0
        for dd, p in devs:
            acc += p
            if r < acc:
                d = dd
                break
        out += [base + d] * int(rng.integers(lens[0], lens[1] + 1))
    return out[:w]


def grain_block(rng, h, w, base, devs=((-1, .3), (1, .22), (-2, .04), (2, .03)), lens=(1, 4), carry=.45, shift=1):
    """A block of `h` rows of body grain: each row is runs of tones, and with probability `carry` a run copies the row above shifted by `shift`
    (grain lines that continue from row to row and stay tied to the board)."""
    a = np.zeros((h, w), int)
    for r in range(h):
        row = runs_row(rng, w, base, devs, lens)
        if r and carry:
            above = np.roll(a[r - 1], shift)
            x = 0
            while x < w:
                n = int(rng.integers(lens[0] + 1, lens[1] + 3))
                if rng.random() < carry:
                    for i in range(n):
                        row[(x + i) % w] = above[(x + i) % w]
                x += n
        a[r] = row
    return a


def to_img(T, rp, col=None, vertical=False):
    img = np.zeros((16, 16, 4), np.uint8)
    for t in range(7):
        img[T == t] = tuple(rp[t]) + (255,)
    if col:
        for (x, y), (rgb, a) in col.items():
            img[y % 16, x % 16, :3] = tint(tuple(img[y % 16, x % 16, :3]), rgb, a)
    if vertical:
        img = np.transpose(img, (1, 0, 2)).copy()
    return img


def save(img, out, name):
    Image.fromarray(img).save(Path(out) / f"{name}.png")
    print("wrote", name)


def cli(builders, default_out=BLOCK):
    a = sys.argv[1:]
    out = Path(default_out)
    if "--out" in a:
        i = a.index("--out")
        out = Path(a[i + 1])
        del a[i:i + 2]
        out.mkdir(parents=True, exist_ok=True)
    for n in a or list(builders):
        save(builders[n](), out, n)
