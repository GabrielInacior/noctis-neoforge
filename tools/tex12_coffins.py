"""Round twelve coffins (19/12/2026): the wooden bodies of the four vampire coffin styles redrawn with the plank engine.

tools/coffin_tex.py builds each face as a procedural base (`surface`) plus an overlay of rims, crosses, bands and emblems.  The committed bases had been
through the density passes and read as noise (bamboo, blobs).  This module swaps ONLY the base for vanilla-craft boards (tools/tex12_planks.py) and keeps
every overlay, then writes the faces that have a wooden base:  plank, side, lidh, lidf, door_lo, door_hi  of vesper, lilin, strigoi and draugr.
(trim, lining and pillow are metal and cloth, and the pine coffin is not touched.)

    python tools/tex12_coffins.py [--out DIR] [style ...]

Standing faces (plank, doors) take the vertical staves, lying faces (side, lids) the horizontal boards.  Run after coffin_tex.py, density.py and court.py.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex12_planks as W
import coffin_tex as C

BLOCK = C.BLOCK


def moss(T, img, rp, S):
    """Strigoi: grey-green boards with moss clumps on the lit edges: two pixels of mid green with one dark green pixel under."""
    g1, g2, g3 = (96, 140, 70), (70, 110, 56), (46, 78, 42)
    for (x, y) in ((2, 0), (10, 5), (6, 11)):
        for dx, c in ((0, g1), (1, g2)):
            img[y % 16, (x + dx) % 16, :3] = c
        img[(y + 1) % 16, x % 16, :3] = g3
    return img


def plain(T, img, rp, S):
    return img


STY = {
    "vesper": dict(base=(100, 54, 80), cool=1.4, warm=.9, k=1.3, motif=plain, mix=[0, 0, 0, 1, -1], bodylen=(2, 5), softend=True),
    "lilin": dict(base=(92, 62, 150), cool=1.2, warm=.8, k=1.2, motif=plain, mix=[0, 0, 0, 1, -1], bodylen=(2, 5), softend=True),
    "strigoi": dict(base=(108, 122, 96), cool=1.1, warm=.9, k=1.2, motif=moss, mix=[0, 0, 0, 1, -1], bodylen=(2, 5), softend=True),
    "draugr": dict(base=(214, 204, 176), cool=.5, warm=1.1, k=.95, motif=plain),
}
SEED = {"vesper": 51, "lilin": 52, "strigoi": 53, "draugr": 54}
for s, d in STY.items():
    W.SPEC[f"coffin_{s}_h"] = dict(d, ends=[[3], [10], [6], [13]], bo=[0, 1, -1, 0], seed=SEED[s])
    W.SPEC[f"coffin_{s}_v"] = dict(d, ends=[[8], [2], [12], [5]], bo=[0, -1, 1, 0], kind="v", seed=SEED[s] + 10)
TILES = {}


def surface(s, x, y, vertical=False, seed=1):
    key = (s, bool(vertical))
    if key not in TILES:
        TILES[key] = W.wood(f"coffin_{s}_{'v' if vertical else 'h'}")
    return tuple(int(v) for v in TILES[key][y % 16, x % 16, :3])


C.surface = surface

# draugr: the iron emblem sat on cream in mid greys (a 1:1 muddle); a darker iron ramp gives it a black outline and a mid-grey fill
C.P["draugr"]["trim"] = ["#08080c", "#1a1c22", "#2c2e38", "#444856", "#666b7a", "#9aa0ae"]
C.P["draugr"]["acc"] = C.P["draugr"]["trim"]
_plank0 = C.KINDS["plank"]


def plank(s):
    """Standing wall.  Vesper gets two gilt straps (lit row, body) and Lilin one inlaid silver seam in place of the old edge columns and dots (a black column and a stray dot); the rest keep coffin_tex."""
    if s not in ("vesper", "lilin"):
        return _plank0(s)
    T = C.P[s]["trim"]
    over = {}
    if s == "vesper":
        for y, cs in ((3, (T[4], T[2])), (12, (T[4], T[2]))):
            for x in range(16):
                over[(x, y)] = cs[0] if x % 5 else T[5]
                over[(x, y + 1)] = cs[1]
    else:
        for y in range(16):
            over[(7, y)] = T[4] if y % 4 else T[5]
            over[(8, y)] = T[2]
    return C.finish(C.fill(s, True, 5), over)


C.KINDS["plank"] = plank
FACES = ["plank", "side", "lidh", "lidf", "door_lo", "door_hi"]


def main():
    a = sys.argv[1:]
    out = BLOCK
    if "--out" in a:
        i = a.index("--out")
        out = Path(a[i + 1])
        del a[i:i + 2]
        out.mkdir(parents=True, exist_ok=True)
    for s in a or list(STY):
        for k in FACES:
            C.KINDS[k](s).save(out / f"coffin_{s}_{k}.png")
            print("wrote", f"coffin_{s}_{k}")


if __name__ == "__main__":
    main()
