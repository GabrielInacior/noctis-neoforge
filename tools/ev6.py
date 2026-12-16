"""Pass 6 evaluation helper: metrics of builders or files next to the vanilla percentiles.

    python tools/ev6.py name [name ...]            metrics of the shipped faces
    python tools/ev6.py --build name [name ...]    metrics of what finish_blocks would draw now (no write)
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clean_metric as C
import repeat_metric as Rm

BLOCK = C.BLOCK


def row(name, rgb):
    m = C.measure(rgb)
    r = Rm.measure(rgb)
    return (f"{name:34s} iso {m['iso']:.3f} coh {m['coh']:.3f} chk {m['chk']:.3f} tones {m['tones']:2d} std {m['std']:5.1f} | "
            f"sub {r[0]:.2f} peak {r[1]:.2f} strong {r[2]:.2f} {'OFFENDER' if Rm.offender(r) else 'ok'}")


if __name__ == "__main__":
    a = sys.argv[1:]
    build = "--build" in a
    names = [x for x in a if not x.startswith("--")]
    if build:
        import finish_blocks as F
    for n in names:
        if build:
            res = F.SPECS[n]()
            rgb = res[0] if isinstance(res, tuple) else res
            rgb = np.asarray(rgb, np.uint8)
        else:
            rgb = np.array(Image.open(BLOCK / f"{n}.png").convert("RGB").crop((0, 0, 16, 16)))
        print(row(n, rgb))
