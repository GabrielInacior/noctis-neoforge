"""Median craft metrics of a set of our faces before (git rev) and after, next to a vanilla set.
    python tools/tex_cmp.py REV "regex of our names" "regex of vanilla names"
"""
import io
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex_metric as M

KEYS = ("tones", "span", "contr", "step", "cl", "aniso", "lowf", "hue")


def med(d):
    ms = [M.measure(x) for x in d.values()]
    return {k: round(float(np.median([m[k] for m in ms])), 2) for k in KEYS}, len(ms)


def main(rev, ours_rx, van_rx):
    ours = {k: v for k, v in M.load_dir(M.OURS).items() if re.search(ours_rx, k)}
    before = {}
    for k in ours:
        r = subprocess.run(["git", "show", f"{rev}:src/main/resources/assets/noctis/textures/block/{k}.png"], cwd=M.ROOT, capture_output=True)
        if r.returncode == 0:
            t = M.face(Image.open(io.BytesIO(r.stdout)))
            if t is not None:
                before[k] = t
    van = {k: v for k, v in M.load_vanilla().items() if re.search(van_rx, k)}
    for lab, d in (("vanilla", van), ("before", before), ("after", ours)):
        m, n = med(d)
        print(f"{lab:8s} n={n:3d} " + " ".join(f"{k} {m[k]}" for k in KEYS))


if __name__ == "__main__":
    main(*sys.argv[1:4])
