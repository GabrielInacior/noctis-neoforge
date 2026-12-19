"""Metal decor faces drawn the way vanilla draws metal blocks (round five, 19/12/2026).

Read off `iron_block` and `copper_block`: a one pixel bevel (lit top and left, shadowed bottom and right), and inside it a soft diagonal ramp
that steps one tone at a time with short runs, never a flat fill and never noise.  Plates are bevelled separately so seams read as seams.

    ramp(base)        seven tones, 0 darkest .. 6 lightest
    plate(img, ...)   one bevelled plate with a light-from-upper-left interior ramp and optional rivets
    pipe(img, ...)    a vertical organ pipe: dark rim, ramp across the width, rings

Faces: decor_blackiron, decor_brass, decor_silver, decor_chain, crypt_iron, crypt_pipe, crypt_pipe_mouth, crypt_chandelier.
    python tools/tex5_metal.py [--out DIR] [name ...]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"
FACT = (0.46, 0.60, 0.77, 0.90, 1.0, 1.12, 1.28)


def ramp(base, cool=1.0, warm=1.0, k=1.0):
    out = []
    for f in (1 + (x - 1) * k for x in FACT):
        r, g, b = base[0] * f, base[1] * f, base[2] * f
        if f < 0.8:
            r, b = r * (1 - 0.05 * cool), b * (1 + 0.1 * cool)
        elif f > 1.1:
            r, b = r * (1 + 0.02 * warm), b * (1 - 0.05 * warm)
        out.append(tuple(int(max(0, min(255, round(v)))) for v in (r, g, b)))
    return out


def plate(t, x0, y0, w, h, rng, mid=3, spread=1.6, rivets=False, bevel=True):
    """Tone indices into t.  Interior tone falls from upper left to lower right by `spread` steps, with a run-biased jitter."""
    for dy in range(h):
        prev = None
        for dx in range(w):
            x, y = x0 + dx, y0 + dy
            if bevel and (dy == 0 or dx == 0):
                tone = 6 if dy == 0 else 5
                if dy == 0 and dx == w - 1:
                    tone = 4
            elif bevel and (dy == h - 1 or dx == w - 1):
                tone = 1 if dy == h - 1 else 2
            else:
                g = (dx / max(w - 1, 1) + dy / max(h - 1, 1)) / 2.0  # 0 at the lit corner .. 1 at the shadow corner
                tone = int(round(mid + 0.8 - spread * g))
                if prev is not None and rng.random() < 0.55:
                    tone = prev
                elif rng.random() < 0.3:
                    tone += int(rng.choice([-1, 1]))
                tone = max(2, min(5, tone))
                prev = tone
            t[y % 16, x % 16] = tone
    if rivets:
        for rx, ry in ((x0 + 2, y0 + 2), (x0 + w - 3, y0 + 2), (x0 + 2, y0 + h - 3), (x0 + w - 3, y0 + h - 3)):
            t[ry % 16, rx % 16] = 0
            t[ry % 16, (rx - 1) % 16] = 5
            t[(ry - 1) % 16, rx % 16] = 5


def pipe(t, x0, w, rng, rings=(5, 11), y0=0, y1=16):
    """A vertical cylinder: tone across the width follows a lit-left profile, rings are dark bands with a lit lip below."""
    prof = {4: [1, 4, 6, 3], 3: [1, 5, 3], 5: [1, 4, 6, 4, 2], 6: [1, 4, 6, 5, 3, 1]}[w]
    for y in range(y0, y1):
        for dx in range(w):
            t[y, (x0 + dx) % 16] = prof[dx]
            if rng.random() < 0.18 and prof[dx] in (4, 5):
                t[y, (x0 + dx) % 16] = prof[dx] - 1
    for ry in rings:
        for dx in range(w):
            t[ry, (x0 + dx) % 16] = 1 if dx else 0
            t[(ry + 1) % 16, (x0 + dx) % 16] = 6 if dx < w - 1 else 4


def render(t, rp):
    out = np.zeros((16, 16, 4), np.uint8)
    for k in range(7):
        out[t == k] = rp[k] + (255,)
    return out


def blackiron(rng):
    t = np.zeros((16, 16), int)
    plate(t, 0, 0, 16, 8, rng, mid=3, spread=1.4, rivets=True)
    plate(t, 0, 8, 16, 8, rng, mid=3, spread=1.4, rivets=True)
    return render(t, ramp((74, 76, 92), 1.6, 0.4))


def brass(rng):  # ridged sheet: four vertical flutes, lit on the left of each
    t = np.zeros((16, 16), int)
    for i in range(4):
        pipe(t, i * 4, 4, rng, rings=())
    for y in (0, 15):  # a rolled lip top and bottom
        for x in range(16):
            t[y, x] = 6 if y == 0 else 1
    return render(t, ramp((170, 128, 62), 0.8, 1.2, 0.7))


def silver(rng):  # staggered plates, 16 x 8 split 8 + 8, joint offset by four on the second row
    t = np.zeros((16, 16), int)
    plate(t, 0, 0, 10, 8, rng, mid=4, spread=1.2)
    plate(t, 10, 0, 6, 8, rng, mid=4, spread=1.2)
    plate(t, 0, 8, 6, 8, rng, mid=4, spread=1.2)
    plate(t, 6, 8, 10, 8, rng, mid=4, spread=1.2)
    return render(t, ramp((160, 172, 192), 0.9, 0.6, 0.6))


def crypt_iron(rng):  # 2 x 2 riveted plates with rust running from the lower joints
    t = np.zeros((16, 16), int)
    for (x, y) in ((0, 0), (8, 0), (0, 8), (8, 8)):
        plate(t, x, y, 8, 8, rng, mid=3, spread=1.3, rivets=True)
    img = render(t, ramp((84, 76, 80), 1.3, 0.8))
    rust = [(0.5, 3), (5, 6), (5, 7), (12, 5), (12, 6), (12, 14), (4, 13), (4, 14), (10, 2)]
    for x, y in rust:
        img[int(y), int(x)] = (158, 78, 40, 255) if y % 2 else (120, 58, 34, 255)
    return img


def crypt_pipe(rng, mouth=False):
    t = np.zeros((16, 16), int)
    for i in range(4):
        pipe(t, i * 4, 4, rng, rings=(2, 13))
        if mouth:
            for y in range(5, 11):
                t[y, i * 4 + 1] = 0
                t[y, i * 4 + 2] = 0
    img = render(t, ramp((166, 126, 62), 0.9, 1.2, 0.6))
    if mouth:  # the mouth slots read as a dark gap, not as another tone: pure near-black
        for i in range(4):
            for y in range(5, 11):
                img[y, i * 4 + 1] = (22, 14, 10, 255)
                img[y, i * 4 + 2] = (30, 20, 12, 255)
    return img


def chain(rng):  # dark iron backing, one chain of alternating links down the middle (face-on link: ring, edge-on link: bar)
    t = np.ones((16, 16), int)
    for y in range(16):
        for x in range(16):
            t[y, x] = 1 if (x + y) % 5 else 2
    img = render(t, ramp((60, 62, 72), 1.4, 0.4))
    rp = ramp((150, 154, 166), 1.0, 0.5)
    link = {  # (dx, dy): tone, relative to the link's upper left
        "ring": ["0660", "6..4", "6..4", "0440"],
        "bar": ["..6..", "..5..", "..4..", "..2.."],
    }
    y = 0
    kind = 0
    while y < 16:
        if kind == 0:
            for dy, row in enumerate(link["ring"]):
                for dx, ch in enumerate(row):
                    if ch == ".":
                        continue
                    yy, xx = (y + dy) % 16, (6 + dx) % 16
                    img[yy, xx] = rp[int(ch)] + (255,) if ch != "0" else (20, 22, 28, 255)
            y += 4
        else:
            for dy in range(4):
                img[(y + dy) % 16, 7] = rp[[6, 5, 4, 2][dy]] + (255,)
                img[(y + dy) % 16, 8] = rp[[4, 3, 2, 1][dy]] + (255,)
            y += 4
        kind ^= 1
    return img


def chandelier(rng):  # forged iron lattice: diagonal bars, each bar lit along its upper edge
    t = np.zeros((16, 16), int)
    for y in range(16):
        for x in range(16):
            d = (x - y) % 8
            t[y, x] = {0: 6, 1: 4, 2: 3, 3: 1, 4: 0, 5: 0, 6: 1, 7: 2}[d]
    return render(t, ramp((86, 86, 98), 1.4, 0.5))


def gilded(rng):  # gold trim: a lit rail top and bottom with a beaded centre course
    t = np.zeros((16, 16), int)
    plate(t, 0, 0, 16, 5, rng, mid=4, spread=1.0)
    plate(t, 0, 11, 16, 5, rng, mid=4, spread=1.0)
    for y in range(5, 11):
        for x in range(16):
            t[y, x] = 3
    for x in range(1, 16, 4):  # beads: a lit pixel over a dark one, three rows
        for dy, tone in ((6, 5), (7, 6), (8, 4), (9, 1)):
            t[dy, x] = tone
            t[dy, x + 1] = tone if dy in (7, 8) else 3
    return render(t, ramp((214, 164, 62), 0.7, 1.4))


MAKERS = {
    "decor_blackiron": blackiron, "decor_brass": brass, "decor_silver": silver, "crypt_iron": crypt_iron,
    "crypt_pipe": crypt_pipe, "crypt_pipe_mouth": lambda r: crypt_pipe(r, True), "decor_chain": chain,
    "crypt_chandelier": chandelier,
}


def build(name):
    return MAKERS[name](np.random.default_rng(sum(map(ord, name))))


def main():
    a = sys.argv[1:]
    out = BLOCK
    if "--out" in a:
        i = a.index("--out")
        out = Path(a[i + 1])
        del a[i:i + 2]
        out.mkdir(parents=True, exist_ok=True)
    for n in a or MAKERS:
        Image.fromarray(build(n)).save(out / f"{n}.png")
        print("wrote", n)


if __name__ == "__main__":
    main()
