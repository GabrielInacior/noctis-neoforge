"""Round fourteen, court inlays that join (20/12/2026).

Owner feedback: vanilla blocks have no frame, side by side they join into one surface.  Round twelve's inlays were one medallion in a dark edge
line plus bevel ring, so a floor of them showed a grid of frames.  Round fourteen keeps every society's motif and palette (the masks, painters and
SOC table of tex12_court.py are reused unchanged) and replaces only the tile: no edge line, no bevel ring.  The field runs to the very edge in one
tone family, carries a lattice that is periodic over 8 px (so it continues across the tile edge), and the medallion sits in the middle.

    python tools/tex14_court.py [--out DIR] [--variant A|C] [name ...]
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex12_court as C

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"
mix, hx = C.mix, C.hx
WHITE = np.array([255, 255, 255.])


LD, LL = .80, .10     # lattice line (dark) and its lit twin
SOFT = {"dawn": (.90, .06), "arcanum": (.90, .06), "moonhowl": (.84, .08)}      # light fields take a fainter lattice


def paint_motif(t, name, S):
    if name in C.CUSTOM:
        C.CUSTOM[name](t, S)
    else:
        C.shade_motif(t, C.MASKS[name], S)


def field(S, name, variant="C"):
    """The field: one tone to the very edge.  C: raised diagonal ridges (a diamond lattice with vertices at the edge midpoints, one whole diamond
    round the medallion and one made of the four corners), a four pixel stud at the tile corner; ridges stop one pixel short of the motif."""
    f = S["field"]
    S["fieldd"] = f * .74
    S["fieldl"] = mix(f, WHITE, .16)
    t = np.zeros((16, 16, 3))
    t[:, :] = f
    # where the motif will go (plus a one pixel halo): no ridge there
    probe = np.full((16, 16, 3), -1.0)
    paint_motif(probe, name, dict(S))
    hit = (probe[:, :, 0] != -1.0)
    halo = hit.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            halo |= np.roll(np.roll(hit, dy, 0), dx, 1)
    ld, ll = SOFT.get(name, (LD, LL))
    d, l = f * ld, mix(f, WHITE, ll)
    for y in range(16):
        for x in range(16):
            if halo[y, x]:
                continue
            if (x + y) % 8 == 0 or (x - y) % 8 == 0:
                t[y, x] = d
            elif (x + y) % 8 == 1 or (x - y) % 8 == 7:
                t[y, x] = l
    return t


def tile(name, variant="C"):
    S = C.SOC[name]
    t = field(S, name, variant)
    paint_motif(t, name, S)
    return t


if __name__ == "__main__":
    a = sys.argv[1:]
    out = Path(a[a.index("--out") + 1]) if "--out" in a else BLOCK
    var = a[a.index("--variant") + 1] if "--variant" in a else "A"
    out.mkdir(parents=True, exist_ok=True)
    want = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] not in ("--out", "--variant"))]
    for n in C.SOC:
        if want and n not in want and f"{n}_court_inlay" not in want:
            continue
        C.png(tile(n, var)).save(out / f"{n}_court_inlay.png")
