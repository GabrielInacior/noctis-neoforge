"""Lattice metric (pass 7): does a tile show a regular grid of marks when repeated?

The tile is repeated, so its circular autocorrelation of luminance at a lag (dx, dy) says how much the surface looks like itself
shifted by that lag. A lattice (marks every 8 px, streaks every 5 px) is a high autocorrelation at some lag between 3 and 13 px away
from zero. `lat` is the largest normalised autocorrelation over lags with 3 <= |dx| + |dy| and both |dx|, |dy| <= 13 (wrapped), excluding the
trivial neighbourhood of 0. Vanilla ground faces sit at about 0.25 to 0.45; a visible lattice is above 0.55.

    python tools/lattice_metric.py [--src now|DIR] names...
"""
import argparse
import io
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"


def lat(rgb):
    L = rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114
    L = L - L.mean()
    var = (L ** 2).mean() + 1e-9
    F = np.fft.fft2(L)
    ac = np.fft.ifft2(F * np.conj(F)).real / (L.size * var)
    best, at = -1, (0, 0)
    for dy in range(16):
        for dx in range(16):
            ddx, ddy = min(dx, 16 - dx), min(dy, 16 - dy)
            if ddx + ddy < 3:
                continue
            if ac[dy, dx] > best:
                best, at = ac[dy, dx], (dx, dy)
    return float(best), at


def jar():
    c = sorted((ROOT / "build/moddev/artifacts").glob("minecraft-patched-*-merged.jar"))
    return zipfile.ZipFile(c[-1])


def vanilla(n):
    z = jar()
    return np.array(Image.open(io.BytesIO(z.read(f"assets/minecraft/textures/block/{n}.png"))).convert("RGB").crop((0, 0, 16, 16)))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="now")
    ap.add_argument("--vanilla", action="store_true")
    ap.add_argument("names", nargs="+")
    a = ap.parse_args()
    for n in a.names:
        if a.vanilla:
            rgb = vanilla(n)
        else:
            d = BLOCK if a.src == "now" else Path(a.src)
            rgb = np.array(Image.open(d / f"{n}.png").convert("RGB").crop((0, 0, 16, 16)))
        v, at = lat(rgb)
        print(f"{n:30s} lat {v:.2f} at {at}")
