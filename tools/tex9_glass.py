"""Glass beyond the emblem windows, round nine (19/12/2026): the unlit salon lantern glass and the two mirrors.

salon_*_glass_off (8): the unlit state was an unrelated dark board with diagonal glints (it read as a cabinet door).  It is now the lit lantern's own picture
(same frame, same rings, same core) smoked: the tones are pulled most of the way to a dark tint of the faction hue and a vanilla glass glint is added at the
upper left, so switching the lamp off visibly puts the same glass out.
mirror_glass: a translucent silver pane (alpha 170 field, 235 frame) with a lit top-left bevel, a shaded bottom-right bevel, a diagonal gradient dithered
between six tones and two white glint streaks.  salon_mirror: the same silver, opaque, in a bronze frame.

    python tools/tex9_glass.py [--out DIR]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"
FACTIONS = ("ashen", "cinder", "dawn", "frost", "pale", "penitent", "thorn", "vesper")


def smoke(on):
    a = np.asarray(on.convert("RGBA")).astype(float)
    rgb = a[..., :3]
    lum = rgb @ (.299, .587, .114)
    lo, hi = np.percentile(lum, 5), np.percentile(lum, 95)
    dark = rgb.reshape(-1, 3)[np.argsort(lum.reshape(-1))[: max(4, rgb.shape[0] * rgb.shape[1] // 6)]].mean(axis=0)
    tint = dark * .32 + np.array([10, 14, 20])
    t = np.clip((lum - lo) / max(1, hi - lo), 0, 1)[..., None]
    out = tint + (rgb - dark) * .34 * (.4 + .6 * t)  # the structure survives at a third of its contrast
    out = np.clip(out, 0, 255)
    # a vanilla glass glint at the upper left (two short diagonal strokes)
    glint = np.clip(tint + np.array([84, 90, 100]), 0, 255)
    for (x, y) in ((2, 2), (3, 3), (2, 4), (4, 2)):
        out[y, x] = glint
    r = np.dstack([out, np.full(out.shape[:2] + (1,), 255.0)])
    return Image.fromarray(r.astype(np.uint8), "RGBA")


def silver(alpha_field, alpha_frame, frame_lit, frame_shade, opaque_extra=None):
    tones = [(228, 236, 246), (206, 216, 232), (184, 196, 216), (162, 176, 198), (142, 156, 180), (122, 136, 162)]
    a = np.zeros((16, 16, 4), np.uint8)
    for y in range(16):
        for x in range(16):
            u = (x + y) / 30 * (len(tones) - 1)
            k = int(u)
            f = u - k
            k2 = min(k + 1, len(tones) - 1)
            if f > [.25, .75, .5, 0, .6, .15][(x * 3 + y * 5) % 6]:  # ordered dither between the two neighbouring tones
                k = k2
            a[y, x] = (*tones[k], alpha_field)
    for i in range(16):  # bevel: lit top and left, shaded bottom and right
        a[0, i] = (*frame_lit, alpha_frame)
        a[i, 0] = (*frame_lit, alpha_frame)
        a[15, i] = (*frame_shade, alpha_frame)
        a[i, 15] = (*frame_shade, alpha_frame)
    a[0, 15] = a[15, 0] = (*[(l + s) // 2 for l, s in zip(frame_lit, frame_shade)], alpha_frame)
    for (x, y) in ((3, 10), (4, 9), (5, 8), (6, 7), (7, 6), (8, 5)):  # the long streak: one white pixel line with a pale neighbour below it
        a[y, x] = (255, 255, 255, 255)
    for (x, y) in ((4, 10), (5, 9), (6, 8), (7, 7), (8, 6)):
        a[y, x] = (238, 244, 252, 255)
    for (x, y) in ((10, 7), (11, 6), (12, 5)):
        a[y, x] = (250, 252, 255, 255)
    return Image.fromarray(a, "RGBA")


def build():
    out = {}
    for f in FACTIONS:
        out[f"salon_{f}_glass_off"] = smoke(Image.open(BLOCK / f"salon_{f}_glass.png"))
    out["mirror_glass"] = silver(170, 235, (236, 242, 250), (96, 108, 130))
    sm = silver(255, 255, (214, 168, 76), (112, 78, 32))
    sm_a = np.asarray(sm).copy()
    for i in range(1, 15):  # a second bronze ring: a frame, not a bevel
        sm_a[1, i] = sm_a[i, 1] = (176, 132, 56, 255)
        sm_a[14, i] = sm_a[i, 14] = (140, 98, 40, 255)
    out["salon_mirror"] = Image.fromarray(sm_a, "RGBA")
    return out


if __name__ == "__main__":
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else BLOCK
    out.mkdir(parents=True, exist_ok=True)
    for n, im in build().items():
        im.save(out / f"{n}.png")
