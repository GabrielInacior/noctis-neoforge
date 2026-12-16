"""Tile repetition ("wallpaper") metric for block textures.

A tile repeats exactly every 16 px in a wall, so the autocorrelation at 16 px is always 1 and says nothing. What the eye
finds in a wall is (a) a localised loud motif that returns every 16 px, and (b) a strong internal lattice of identical
marks, both at contrast the material does not have in vanilla. Computed on the face as it ships (after the density pass),
on RGB, circularly:

    sub     best sub-lattice self-similarity: 1 - mean|T - shift(T)| / (2 mean|T - mean|), maximised over shifts
            (8,0) (0,8) (8,8) (8,4) (4,8) (0,4) (4,0). 1 = the tile is made of identical copies of a smaller cell.
            Vanilla brickwork is also high (its mortar grid is exact), so sub alone is not a verdict.
    peak    loudest local-contrast window (5x5 std) divided by the tile mean. One loud spot in quiet surroundings is
            high (a face, a rune, a lantern); vanilla p90 is 1.8, p99 2.7.
    strong  share of neighbour steps with a luminance jump above 45 (outlines, bright accents). Vanilla median 0.05.

A face is an offender when peak >= 1.8 (louder than 90 percent of vanilla) or when sub >= 0.75 and strong >= 0.15
(an exact lattice of loud marks: wallpaper, not brickwork).

    python tools/repeat_metric.py [--src base|now|DIR] [--top 60] [--offenders] [names...]

Vanilla numbers come from the merged dev jar. 'base' is tools/density_base (before the density pass), 'now' is the
resources, DIR any folder of pngs.
"""
import argparse
import io
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"
BASE = ROOT / "tools/density_base"
SHIFTS = [(8, 0), (0, 8), (8, 8), (8, 4), (4, 8), (0, 4), (4, 0)]
PEAK_LIMIT, SUB_LIMIT, STRONG_LIMIT = 1.8, 0.75, 0.15


def lum(a):
    return a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114


def blur(a, r):
    k = np.ones(2 * r + 1) / (2 * r + 1)
    for ax in (0, 1):
        a = sum(np.roll(a, s, ax) * k[s + r] for s in range(-r, r + 1))
    return a


def measure(rgb):
    X = rgb.astype(float)
    d = np.abs(X - X.mean((0, 1))).mean() + 1e-6
    sub = max(1 - np.abs(X - np.roll(np.roll(X, dy, 0), dx, 1)).mean() / (2 * d) for dx, dy in SHIFTS)
    L = lum(X)
    v = blur((L - blur(L, 2)) ** 2, 2) ** 0.5
    peak = float(v.max() / (v.mean() + 1e-6))
    strong = float((np.abs(L - np.roll(L, 1, 0)) > 45).mean() * 0.5 + (np.abs(L - np.roll(L, 1, 1)) > 45).mean() * 0.5)
    return float(sub), peak, strong


def offender(m):
    return m[1] >= PEAK_LIMIT or (m[0] >= SUB_LIMIT and m[2] >= STRONG_LIMIT)


def vanilla_faces():
    cands = sorted((ROOT / "build/moddev/artifacts").glob("minecraft-patched-*-merged.jar"))
    out = {}
    with zipfile.ZipFile(cands[-1]) as z:
        for n in z.namelist():
            if n.startswith("assets/minecraft/textures/block/") and n.endswith(".png") and "/" not in n[32:]:
                im = Image.open(io.BytesIO(z.read(n))).convert("RGBA")
                if im.size[0] != 16 or im.size[1] < 16:
                    continue
                im = im.crop((0, 0, 16, 16))
                a = np.array(im)
                if (a[..., 3] < 255).any():
                    continue
                out[Path(n).stem] = a[..., :3]
    return out


_V = None


def vanilla_stats():
    global _V
    if _V is None:
        _V = np.array([measure(a) for a in vanilla_faces().values()])
    return _V


def _unused():
    if False:
        pass
    return _V


def load(path):
    im = Image.open(path).convert("RGBA").crop((0, 0, 16, 16))
    a = np.array(im)
    return a[..., :3], (a[..., 3] < 255).any()


def faces(src):
    if src == "now":
        files = sorted(BLOCK.glob("*.png"))
        return [(p.stem, p) for p in files]
    if src == "base":
        files = sorted(BLOCK.glob("*.png"))
        return [(p.stem, BASE / p.name if (BASE / p.name).exists() else p) for p in files]
    d = Path(src)
    return [(p.stem, p) for p in sorted(d.glob("*.png"))]


def table(src, names=None):
    rows = []
    for stem, p in faces(src):
        if names and stem not in names:
            continue
        if stem.endswith(("_s", "_glow")) or not p.exists():
            continue
        im = Image.open(p)
        if im.size != (16, 16):
            continue
        rgb, alpha = load(p)
        if alpha:
            continue
        rows.append((stem, measure(rgb)))
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="now")
    ap.add_argument("--top", type=int, default=80)
    ap.add_argument("--offenders", action="store_true")
    ap.add_argument("names", nargs="*")
    a = ap.parse_args()
    V = vanilla_stats()
    print("vanilla (p50 / p90 / p99)   sub %.2f/%.2f/%.2f   peak %.2f/%.2f/%.2f   strong %.2f/%.2f/%.2f" % tuple(
        v for i in range(3) for v in np.percentile(V[:, i], [50, 90, 99])))
    print("vanilla offenders by the rule: %d of %d" % (sum(offender(m) for m in V), len(V)))
    rows = table(a.src, set(a.names) or None)
    rows.sort(key=lambda r: -(r[1][1] / PEAK_LIMIT + r[1][0] * r[1][2] * 4))
    n = 0
    for stem, m in rows:
        if a.offenders and not offender(m):
            continue
        print(f"{stem:34s} sub {m[0]:.2f}  peak {m[1]:.2f}  strong {m[2]:.2f}  {'OFFENDER' if offender(m) else ''}")
        n += 1
        if n >= a.top:
            break
    print(f"{sum(offender(m) for _, m in rows)} offenders among {len(rows)} faces")
