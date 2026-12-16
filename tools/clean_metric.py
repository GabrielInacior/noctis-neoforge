"""Cleanliness metrics for 16x16 block faces (the hard gate of the density pass, see docs/BLOCK_TEXTURES.md).

Vanilla faces are clean: few tones, coherent clusters and strokes, nothing lives alone as a single speckle, no dithering.
All values are computed on luminance, circularly (the face tiles), over opaque pixels.

    iso     share of pixels whose luminance differs by more than 6 from ALL FOUR neighbours (lone speckles)
    coh     share of pixels that belong to a 4-connected cluster of at least 3 pixels that are within 6 luminance of
            their neighbours in the cluster (coherent tone areas, strokes). Higher is cleaner
    chk     share of 2x2 windows that are a checkerboard (both diagonals nearly equal, the two diagonals more than 6 apart)
    tones   number of distinct colours that cover at least 1.5 percent of the face (4 pixels)
    std     standard deviation of luminance in the face. Vanilla bricks and stone sit around 10 to 20; a face far above
            has loud contrast, far below is flat

    python tools/clean_metric.py [--src base|now|DIR] [names...]     table vanilla vs ours, plus the worst faces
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
T = 6.0


def lum(a):
    return a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114


def measure(rgb):
    L = lum(rgb.astype(float))
    S = L.shape[0]
    nb = [np.roll(L, s, ax) for ax in (0, 1) for s in (1, -1)]
    iso = float(np.mean(np.all([np.abs(L - n) > T for n in nb], axis=0)))
    # clusters
    lab = -np.ones(L.shape, int)
    comp = 0
    inside = 0
    for y in range(S):
        for x in range(S):
            if lab[y, x] >= 0:
                continue
            lab[y, x] = comp
            st = [(y, x)]
            size = 0
            while st:
                cy, cx = st.pop()
                size += 1
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ny, nx = (cy + dy) % S, (cx + dx) % S
                    if lab[ny, nx] < 0 and abs(L[ny, nx] - L[cy, cx]) <= T:
                        lab[ny, nx] = comp
                        st.append((ny, nx))
            if size >= 3:
                inside += size
            comp += 1
    coh = inside / L.size
    a, b, c, d = L, np.roll(L, -1, 1), np.roll(L, -1, 0), np.roll(np.roll(L, -1, 0), -1, 1)
    chk = float(np.mean((np.abs(a - d) <= T) & (np.abs(b - c) <= T) & (np.abs((a + d) / 2 - (b + c) / 2) > T)))
    cols, cnt = np.unique(rgb.reshape(-1, 3), axis=0, return_counts=True)
    tones = int((cnt >= max(4, 0.015 * L.size)).sum())
    return dict(iso=iso, coh=float(coh), chk=chk, tones=tones, std=float(L.std()))


KEYS = ("iso", "coh", "chk", "tones", "std")


def vanilla_faces():
    cands = sorted((ROOT / "build/moddev/artifacts").glob("minecraft-patched-*-merged.jar"))
    out = {}
    with zipfile.ZipFile(cands[-1]) as z:
        for n in z.namelist():
            if n.startswith("assets/minecraft/textures/block/") and n.endswith(".png") and "/" not in n[32:]:
                im = Image.open(io.BytesIO(z.read(n))).convert("RGBA")
                if im.size[0] != 16 or im.size[1] < 16:
                    continue
                a = np.array(im.crop((0, 0, 16, 16)))
                if (a[..., 3] < 255).any():
                    continue
                out[Path(n).stem] = a[..., :3]
    return out


def ours(src, names=None):
    res = {}
    if src in ("base", "now"):
        files = sorted(BLOCK.glob("*.png"))
    else:
        files = sorted(Path(src).glob("*.png"))
    for p in files:
        if p.stem.endswith(("_s", "_glow")) or (names and p.stem not in names):
            continue
        q = BASE / p.name if src == "base" and (BASE / p.name).exists() else p
        if src == "base" and not (BASE / p.name).exists():
            continue
        im = Image.open(q).convert("RGBA")
        if im.size != (16, 16):
            continue
        a = np.array(im)
        if (a[..., 3] < 255).any():
            continue
        res[p.stem] = a[..., :3]
    return res


def table(faces):
    return {k: np.array([measure(a)[k] for a in faces.values()]) for k in KEYS}


def pct(v):
    return np.percentile(v, [25, 50, 75])


def inside_range(m, V, slack=0.0):
    """True when each metric lies in the vanilla p10 to p90 band (iso and chk only need to stay below p90)."""
    ok = {}
    for k in KEYS:
        lo, hi = np.percentile(V[k], [10, 90])
        if k in ("iso", "chk"):
            ok[k] = m[k] <= hi + slack
        elif k == "coh":
            ok[k] = m[k] >= lo - slack
        else:
            ok[k] = lo - slack <= m[k] <= hi + slack
    return ok


def print_table(sets):
    print(f"{'':14s}" + "".join(f"{k:>24s}" for k in KEYS))
    for label, t in sets:
        row = "".join("   %6.3f %6.3f %6.3f" % tuple(pct(t[k])) if k != "tones" and k != "std" else "   %6.1f %6.1f %6.1f" % tuple(pct(t[k])) for k in KEYS)
        print(f"{label:14s}{row}   (n {len(t['iso'])})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="now")
    ap.add_argument("--worst", type=int, default=0)
    ap.add_argument("names", nargs="*")
    a = ap.parse_args()
    V = table(vanilla_faces())
    O = ours(a.src, set(a.names) or None)
    OT = table(O)
    print("p25 / median / p75")
    print_table([("vanilla", V), (a.src, OT)])
    inr = {k: float(np.mean([inside_range({kk: OT[kk][i] for kk in KEYS}, V)[k] for i in range(len(O))])) for k in KEYS}
    print("share of our faces inside the vanilla p10-p90 band:", {k: round(v, 2) for k, v in inr.items()})
    if a.worst:
        sc = OT["iso"] / max(np.percentile(V["iso"], 90), 1e-6) + (1 - OT["coh"]) + OT["chk"] * 10
        for i in np.argsort(-sc)[: a.worst]:
            n = list(O)[i]
            print(f"  {n:32s} " + " ".join(f"{k} {OT[k][i]:.3f}" for k in KEYS))
