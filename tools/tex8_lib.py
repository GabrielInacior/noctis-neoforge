"""Round eight kit: hand-drawn 16x16 sprites from ASCII rows with a per-sprite palette.

A sprite is 16 strings of 16 characters ('.' = empty).  Every other character is looked up in the palette dict of that sprite.  `ramp_pal(base, ...)` builds
the usual keys from one base colour: '0' outline (the dark step of the material, never black), '1' to '4' dark to light, 'w' specular.
`save(name, rows, pal)` writes textures/item/<name>.png (or --out DIR).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex7_draw as D

ROOT = Path(__file__).resolve().parents[1]
ITEM = ROOT / "src/main/resources/assets/noctis/textures/item"
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"


def hx(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def ramp_pal(base, dark=0.4, light=1.3, spec=None, outline=0.82):
    r = D.ramp(base, 5, dark, light)
    p = {"0": D.shade(r[0], outline), "1": r[1], "2": r[2], "3": r[3], "4": r[4]}
    p["w"] = hx(spec) if spec else tuple(min(255, int(v * 1.15 + 40)) for v in r[4])
    return p


def render(rows, pal):
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), [len(r) for r in rows]
    a = np.zeros((16, 16, 4), np.uint8)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch == ".":
                continue
            c = pal[ch]
            a[y, x] = (*(hx(c) if isinstance(c, str) else c), 255)
    return a


def out_dir(argv):
    if "--out" in argv:
        d = Path(argv[argv.index("--out") + 1])
        d.mkdir(parents=True, exist_ok=True)
        return d
    return ITEM


def save(name, rows, pal, out=ITEM):
    Image.fromarray(render(rows, pal), "RGBA").save(Path(out) / f"{name}.png")


def pad(rows):
    """Accept fewer than 16 rows / shorter rows: pad on the right and bottom with empties."""
    rows = [r.ljust(16, ".") for r in rows]
    return rows + ["." * 16] * (16 - len(rows))


def outlined(rows, pal, k=0.5, keep=(), lit=1.0):
    """Draw `rows` as the body, then add an outline OUTSIDE it: every empty pixel 4-adjacent to a painted one becomes the darkest neighbour times k, so the
    body keeps its full width and the border is the dark step of the part it encloses (vanilla's technique).  Returns an RGBA array.  Characters in
    `keep` are not outlined (glows that should fade into the air)."""
    a = render(rows, pal)
    op = a[..., 3] > 0
    out = a.copy()
    for y in range(16):
        for x in range(16):
            if op[y, x]:
                continue
            best = None
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                xx, yy = x + dx, y + dy
                if 0 <= xx < 16 and 0 <= yy < 16 and op[yy, xx] and rows[yy][xx] not in keep:
                    c = a[yy, xx, :3].astype(float)
                    Ll = c @ (.299, .587, .114)
                    if best is None or Ll < best[0]:
                        best = (Ll, c, dx == 1 or dy == 1)
            if best:
                f = k * (lit if best[2] else 1.0)  # an outline pixel to the left of or above its body is on the lit side
                out[y, x] = (*[int(min(255, v * f)) for v in best[1]], 255)
    return out


def save_arr(name, arr, out=ITEM):
    Image.fromarray(arr.astype(np.uint8), "RGBA").save(Path(out) / f"{name}.png")

