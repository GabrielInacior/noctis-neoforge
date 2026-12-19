"""Body variation for hand-drawn faces whose structure is good and whose bodies are flat (texture round two, 19/12/2026).

Shingles, roof trims, court ashlar and faction bricks were drawn with the right structure (courses, tiles, accents) and one flat tone per
brick.  Vanilla's brick bodies carry a quiet variation of one tone step in clumps of 2 to 3 pixels.  Here exactly that is added, nothing
else: pixels that sit inside a flat run (at least two of four neighbours share their colour) are moved one step (7.5 percent of their
value, a touch warmer when lighter) by a field sampled with tex_paint.paint_fast (shares 0.2 / 0.6 / 0.2, small clumps), strokes, mortar,
outlines and accents (pixels without two like neighbours) are never touched.  The untouched art is kept in tools/enrich_base/ so the pass is
idempotent: the face is always derived from the base, never from its own output.

    python tools/tex_enrich.py --list                 names covered
Registered in finish_blocks.SPECS last.
"""
import re
import sys
import zlib
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex_paint as P

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"
BASE = Path(__file__).with_name("enrich_base")
FACTIONS = "dawn bjorn arcanum bloodmaw frost gunwarden lilin moonhowl nightblade strigoi thornhide vesper draugr".split()
try:  # faces redrawn from the sampler in round three are not enriched on top
    import tex_masonry
    import tex_roof
    REDRAWN = set(tex_masonry.NAMES) | set(tex_roof.NAMES)
except ModuleNotFoundError:
    REDRAWN = set()
NAMES = sorted(n for n in (
    [f"{f}_{k}" for f in FACTIONS for k in ("shingle", "shingle_top", "shingle_butt", "roof_trim", "bricks", "court_ashlar")]
    + ["gloom_bricks", "gravemire_bricks", "ivorite_bricks", "veinrock_bricks", "bloodcoral_rock_bricks", "amber_masonry"]) if n not in REDRAWN)


def lum(a):
    return a[..., 0] * .299 + a[..., 1] * .587 + a[..., 2] * .114


def enrich_rgb(rgb, name, amp=.85):
    a = rgb.astype(float)
    key = a[..., 0] * 65536 + a[..., 1] * 256 + a[..., 2]
    like = np.zeros(key.shape, int)
    for ax in (0, 1):
        for s in (1, -1):
            like += (key == np.roll(key, s, ax))
    body = like >= 3
    sd = zlib.crc32(name.encode()) % 9000
    best = None
    for t in range(sd, sd + 6):
        f = P.paint_fast([.2, .6, .2], .7, .5, t, temp=1.8) - 1
        f = np.where(body, f, 0)
        # reject fields with lone nonzero pixels: they read as speckle
        nz = f != 0
        lone = nz & ~(np.roll(nz, 1, 0) | np.roll(nz, -1, 0) | np.roll(nz, 1, 1) | np.roll(nz, -1, 1))
        score = lone.sum() + abs(nz.mean() - .42) * 20
        if best is None or score < best[0]:
            best = (score, f)
    f = best[1]
    out = a * (1 + f[..., None] * .075 * amp)
    out[..., 0] += f * 1.6 * amp
    out[..., 2] -= f * 1.6 * amp
    return np.clip(np.rint(out), 0, 255).astype(np.uint8)


def source(name):
    BASE.mkdir(exist_ok=True)
    b = BASE / f"{name}.png"
    if not b.exists():
        (BASE / f"{name}.png").write_bytes((BLOCK / f"{name}.png").read_bytes())
    return np.asarray(Image.open(b).convert("RGBA"))


def make(name):
    arr = source(name)
    rgb = enrich_rgb(arr[..., :3], name)
    if arr[..., 3].min() < 255:
        return np.concatenate([rgb, arr[..., 3:]], axis=2), None
    return rgb, None  # None: leave the face's emission companions as they are


SPECS = {n: (lambda n=n: make(n)) for n in NAMES if (BLOCK / f"{n}.png").exists() and not (BLOCK / f"{n}_glow.png").exists()}

if __name__ == "__main__":
    if "--list" in sys.argv:
        print("\n".join(sorted(SPECS)))
