"""Print a 16x16 face as a letter grid (a = darkest tone) with the luminance of each tone; the reading aid for hand authoring.

    python tools/tex_grid.py [--vanilla] name [name...]      ours from textures/block, or vanilla from the jar
"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex_metric as M


def grid(a):
    rgb = a[..., :3]
    cols = {}
    for y in range(a.shape[0]):
        for x in range(a.shape[1]):
            cols[tuple(int(v) for v in rgb[y, x])] = cols.get(tuple(int(v) for v in rgb[y, x]), 0) + 1
    order = sorted(cols, key=lambda c: M.lum(np.array(c, float)))
    ch = {c: "abcdefghijklmnopqrstuvwxyz"[i] for i, c in enumerate(order[:26])}
    rows = ["".join(ch.get(tuple(int(v) for v in rgb[y, x]), "?") for x in range(a.shape[1])) for y in range(a.shape[0])]
    legend = "  ".join(f"{ch[c]}={int(M.lum(np.array(c, float)))}#{c[0]:02x}{c[1]:02x}{c[2]:02x}" for c in order[:26])
    return rows, legend


if __name__ == "__main__":
    args = sys.argv[1:]
    van = "--vanilla" in args
    names = [a for a in args if not a.startswith("--")]
    table = M.load_vanilla() if van else M.load_dir(M.OURS)
    for n in names:
        print(n)
        rows, legend = grid(table[n])
        print("\n".join(rows))
        print(legend)
