"""Round seven: score icons from any folder against the comparative's bands, without touching the resources.
    python tools/tex7_score.py DIR [--only REGEX] [--kind item|block]
Prints verdict, failing metrics and the metric values next to the band median for each file of DIR."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from PIL import Image

import compare as C
import compare_roles as R

a = sys.argv[1:]
d = Path(a[0])
only = a[a.index("--only") + 1] if "--only" in a else "."
kind = a[a.index("--kind") + 1] if "--kind" in a else "item"
table = R.ITEMS if kind == "item" else R.BLOCKS
gate = C.IGATE if kind == "item" else C.BGATE
meas = C.imeasure if kind == "item" else C.bmeasure
V = C.load_vanilla(kind)
vm = {n: m for n, x in V.items() if (m := meas(x))}
bands = C.bands_for(table, vm, gate)
thr = {}
for ri, (label, ro, rv, refs) in enumerate(table):
    pool, band = bands[ri]
    sc = [C.judge(vm[n], band, gate)[1] for n in pool]
    thr[ri] = max(float(np.percentile(sc, 90)), 1.0) if sc else 0.0
npass = nfail = 0
for p in sorted(d.glob("*.png")):
    if not re.search(only, p.stem) or p.stem.endswith("_s"):
        continue
    x = C.frame(Image.open(p))
    m = meas(x) if x is not None else None
    if m is None:
        continue
    ri = C.role_of(p.stem, table)
    pool, band = bands[ri]
    fails, score = C.judge(m, band, gate)
    ok = score <= thr[ri]
    npass += ok
    nfail += not ok
    print(f"{'PASS' if ok else 'FAIL'} {p.stem:34} {score:4.1f}  {' '.join(fails):40} area {m.get('area')} contr {m.get('contr', 0):.0f} rim {m.get('rim', 0):.0f}")
print(f"{npass} PASS, {nfail} FAIL")
