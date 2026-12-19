"""Log ends, round six (19/12/2026): rings with a contrast of their own for the five flat woods.

Vanilla's log tops (oak, dark oak, birch) are concentric square rings read off the pixels' distance from the centre: a one pixel bark ring that is
the darkest tone and speckled, a lit ring inside it, then dark and lit rings alternating toward a mid tone centre; four to six tones whose luminance
runs from about 55 to 140 percent of the mean, with a few pixels per ring borrowing the neighbouring ring's tone so the rings wobble.  The five faces
below were three or four tones within 15 percent of each other, rings barely visible (`tones- span- contr-`).  Each wood keeps its own base colour (the
median colour of the old face), and cores that carry a design (the mournwood violet gem, the cinderwood ember) are kept as drawn.

    python tools/tex6_logs.py [--out DIR] [name ...]       sources in tools/tex6_src/logs/
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"
SRC = Path(__file__).with_name("tex6_src") / "logs"
# name -> (ring contrast as a multiple of vanilla's, keep the centre radius): the dark woods need more than the pale ones for the rings to show
FACES = {"sable_log_top": (1.6, -1), "rimewood_log_top": (1.4, -1), "mournwood_log_top": (1.5, 1), "dunecypress_log_top": (1.3, -1), "cinderwood_log_top": (2.2, 1)}
PROFILE = [.98, 1.10, .94, 1.10, 1.18, .94, 1.15, .75]  # mean luminance of ring 0 (centre) to 7 (bark) over eight vanilla log tops, as a share of the face's mean


def lum(a):
    return a[..., 0] * .299 + a[..., 1] * .587 + a[..., 2] * .114


def source(name):
    SRC.mkdir(parents=True, exist_ok=True)
    f = SRC / f"{name}.png"
    if not f.exists():
        Image.open(BLOCK / f"{name}.png").save(f)
    return np.asarray(Image.open(f).convert("RGB")).astype(float)


def tone(base, f, spread):
    k = 1 + (f - 1) * spread
    s = f - 1.0  # darks lean cool, lights warm (vanilla's hue slides the same way)
    return np.clip(base * k * np.array([1 + .25 * s, 1 + .05 * s, 1 - .35 * s]), 0, 255)


def build(name):
    spread, keep = FACES[name]
    a = source(name)
    base = np.median(a.reshape(-1, 3), axis=0)
    rng = np.random.default_rng(sum(map(ord, name)) * 7 + 3)
    out = np.zeros_like(a)
    for y in range(16):
        for x in range(16):
            r = int(max(abs(x - 7.5), abs(y - 7.5)))
            rr = r
            if 0 < r < 7 and rng.random() < .09:  # the ring wobbles: a pixel takes the neighbouring ring's tone
                rr = r + (1 if rng.random() < .5 else -1)
            f = PROFILE[rr] * (1 + .028 * rng.integers(-1, 2) * (1 + (rng.random() < .3)))  # near tones inside each ring, as vanilla has
            out[y, x] = tone(base, round(f / .06) * .06, spread)  # nine or ten distinct tones in all, vanilla oak has nine
            if r <= keep:
                out[y, x] = a[y, x]
    return np.clip(np.rint(out), 0, 255).astype(np.uint8)


SPECS = {n: (lambda n=n: (build(n), None)) for n in FACES}

if __name__ == "__main__":
    a = sys.argv[1:]
    out = BLOCK
    if "--out" in a:
        i = a.index("--out")
        out = Path(a[i + 1])
        del a[i:i + 2]
        out.mkdir(parents=True, exist_ok=True)
    for n in a or FACES:
        Image.fromarray(build(n)).save(out / f"{n}.png")
