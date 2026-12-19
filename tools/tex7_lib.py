"""Round seven helpers for icon work: read and write 16x16 sprites, find the outline, soften a near-black outline into a shade of the material
(vanilla's outlines are the dark step of the colour they enclose, not black: its bow reads rim -13 where ours read -58), cap pure whites.

`soften(im, k, floor)` leaves the interior and the silhouette alone; only the outline pixels move, towards `k` times the mean of their interior
neighbours (never darker than they already are), so the shape and every inner tone stay as drawn.
"""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ITEM = ROOT / "src/main/resources/assets/noctis/textures/item"


def load(name, src=ITEM):
    return np.asarray(Image.open(Path(src) / f"{name}.png").convert("RGBA")).copy()


def save(a, name, out=ITEM):
    Image.fromarray(a.astype(np.uint8), "RGBA").save(Path(out) / f"{name}.png")


def lum(c):
    c = np.asarray(c, float)
    return c[..., 0] * .299 + c[..., 1] * .587 + c[..., 2] * .114


def opaque(a):
    return a[..., 3] > 127


def outline_mask(a):
    op = opaque(a)
    p = np.pad(op, 1)
    edge = ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])
    return op & edge


def soften(a, k=0.5, floor=0.0, cap=None):
    """Move outline pixels towards k * (mean colour of their interior neighbours) when that is lighter; cap = max luminance for any pixel."""
    a = a.copy()
    op = opaque(a)
    ol = outline_mask(a)
    inner = op & ~ol
    H, W = op.shape
    res = a.copy()
    for y, x in zip(*np.nonzero(ol)):
        nb = [a[ny, nx, :3].astype(float) for ny in range(max(0, y - 1), min(H, y + 2)) for nx in range(max(0, x - 1), min(W, x + 2)) if inner[ny, nx]]
        if not nb:
            continue
        m = np.mean(nb, axis=0) * k
        old = a[y, x, :3].astype(float)
        if lum(m) > lum(old):
            res[y, x, :3] = np.clip(np.maximum(m, old), 0, 255).astype(np.uint8)
    if cap is not None:
        L = lum(res[..., :3])
        hot = op & (L > cap)
        f = (cap / np.maximum(L, 1))[..., None]
        res[..., :3] = np.where(hot[..., None], (res[..., :3] * f).astype(np.uint8), res[..., :3])
    return res
