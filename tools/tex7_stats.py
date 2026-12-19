"""Round seven: per family, our median against vanilla's p10 / median / p90 for each gated icon metric, and the failing icons.
    python tools/tex7_stats.py "bows" ["crossbows" ...]        (family label substrings)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import compare as C
import compare_roles as R

rows, V, O, selfv, sk = C.analyse("item")
vm = {n: C.imeasure(a) for n, a in V.items()}
vm = {n: m for n, m in vm.items() if m}
bands = C.bands_for(R.ITEMS, vm, C.IGATE)
for fam in sys.argv[1:]:
    rs = [r for r in rows if fam in r["family"]]
    if not rs:
        continue
    ri = C.role_of(rs[0]["name"], R.ITEMS)
    pool, band = bands[ri]
    print(f"== {rs[0]['family']}: {len(rs)} icons, {sum(r['verdict']=='FAIL' for r in rs)} FAIL, pool {len(pool)}")
    for k in C.IGATE:
        if k in band:
            lo, med, hi = band[k]
            ours = [r["m"][k] for r in rs]
            print(f"  {k:6} vanilla {lo:8.2f} {med:8.2f} {hi:8.2f}   ours min {min(ours):8.2f} med {np.median(ours):8.2f} max {max(ours):8.2f}")
    for r in sorted(rs, key=lambda r: -r["score"]):
        print(f"  {r['verdict']} {r['name']:30} {r['score']:4.1f} {' '.join(r['fails'])}  area {r['m']['area']}")
