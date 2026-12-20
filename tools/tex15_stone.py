"""Round fifteen, stone faces that join (20/12/2026): howl_stone_bottom, crypt_slab, decor_marble, crypt_column, polished_nightstone, mirrorstone.

Round twelve and earlier drew these as a single bevelled box in the tile (a lit rim and a dark rim: seam 4 to 9.7 against vanilla's 2.3), so a floor of
them showed a grid of frames.  Owner feedback 20/12: vanilla blocks have no such edge, they join into one surface.  Each is now a surface that runs
across the tile edge (torus noise, wrapped veins, flutes of period 4, slabs whose joints sit at 0.68 of the body), and each has its own structure:

    howl_stone_bottom  two courses of wide slate slabs (16 wide, the second shifted 8), a joint at 0.68, one hairline crack
    crypt_slab         five flagstones of irregular shape (cells on a torus) with a hairline crack through two of them
    decor_marble       cloud marble: torus noise in four tones, one long cream-gold vein that leaves at the right edge where it enters on the left
    crypt_column       a fluted column of drums: flutes of 4 px (lit, body, body, shade) and a drum joint every 8 rows with a chipped lip
    polished_nightstone smooth night stone: three close navy tones in broad clouds, seven pale star flecks at irregular places, no bevel
    mirrorstone        polished pale blue glass-stone: 45 degree sheen bands (period 16), one bright glint line and a faint twin, no edge line

    python tools/tex15_stone.py [--out DIR] [name ...]

Run AFTER tex12_bricks.py / court.py (same names).  Deterministic.
"""
import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex12_kit as K
import tex15_ashlar as A

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"


def noise(seed, n=4):
    """Smooth value noise on a torus: an n x n lattice interpolated with smoothstep, values 0..1, period 16."""
    r = random.Random(seed)
    g = [[r.random() for _ in range(n)] for _ in range(n)]
    out = np.zeros((16, 16))
    c = 16 / n
    for y in range(16):
        for x in range(16):
            fx, fy = x / c, y / c
            x0, y0 = int(fx) % n, int(fy) % n
            tx, ty = fx - int(fx), fy - int(fy)
            tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
            a = g[y0][x0] * (1 - tx) + g[y0][(x0 + 1) % n] * tx
            b = g[(y0 + 1) % n][x0] * (1 - tx) + g[(y0 + 1) % n][(x0 + 1) % n] * tx
            out[y, x] = a * (1 - ty) + b * ty
    return out


def quant(f, cuts):
    """Noise to tone indices by quantile cuts (e.g. [.25, .6, .9] gives four tones with those shares)."""
    flat = np.sort(f.flatten())
    th = [flat[min(255, int(256 * c))] for c in cuts]
    T = np.zeros((16, 16), int)
    for t in th:
        T += (f >= t).astype(int)
    return T


def rgb(pal, T):
    img = np.zeros((16, 16, 3))
    for y in range(16):
        for x in range(16):
            img[y, x] = pal[T[y, x]]
    return img


def finish(img):
    return np.clip(img + .5, 0, 255).astype(np.uint8)


def howl():
    S = dict(base="#4f6272", shade="#1a2632", light="#a8bccb", seed=171, k=1.1, grain=.6, mr=.68, hl=1)
    L = A.courses([(8, 0, [16]), (8, 8, [16])])
    T = A.render(L, S)
    # one hairline crack across the second course, a tone under the body, ending in a dark pixel
    return T


def howl_cracked():
    img = howl()
    pal = K.ramp("#4f6272", "#1a2632", "#a8bccb", 1.1 * K.KB)
    for (x, y) in ((3, 9), (3, 10), (4, 11), (4, 12), (5, 13)):
        img[y, x] = np.clip(pal[2] * .95, 0, 255)
    img[13, 5] = pal[1]
    return img


def slab():
    S = dict(base="#5c5468", shade="#1c1626", light="#b4a8c8", seed=172, k=1.1, grain=.6, mr=.68, hl=1, mnoise=.15)
    L = A.voronoi([(3, 3), (11, 2), (7, 8), (14, 10), (2, 12)])
    img = A.render(L, S)
    pal = K.ramp(S["base"], S["shade"], S["light"], S["k"] * K.KB)
    for (x, y) in ((11, 4), (11, 5), (10, 6), (10, 7), (9, 7), (3, 6), (4, 7), (4, 8)):
        img[y, x] = np.clip(pal[2] * .92, 0, 255)
    return img


def marble():
    pal = K.ramp("#d8d0bc", "#8a7e66", "#fffaf0", 0.9 * K.KB)
    f = noise(181, 4) * .65 + noise(182, 8) * .35
    T = quant(f, [.22, .55, .85])          # four tones: 2, 3, 4, 5 (cloud)
    T = T + 2
    img = rgb(pal, T)
    vein = K.h2c("#c4b48e")
    vein2 = K.h2c("#a8a094")
    # one long vein that leaves the tile at the right edge exactly where it enters on the left (period 16 in x, wraps in y after 16 rows)
    path, y = [], 3.0
    for x in range(16):
        y += .75 + .5 * math.sin(x / 2.3 + 1.0)
        path.append(int(round(y)) % 16)
    for x, yy in enumerate(path):
        img[yy, x] = vein
        if x % 5 == 1:
            img[(yy + 1) % 16, x] = vein * .6 + pal[3] * .4
    return img


def column():
    pal = K.ramp("#9c9482", "#3a3426", "#e4dcc8", 1.15 * K.KB)
    rng = random.Random(191)
    T = np.zeros((16, 16), int)
    flute = (5, 4, 3, 2)               # lit, body, body, shade
    for y in range(16):
        for x in range(16):
            T[y, x] = flute[x % 4]
    # drum joints every 8 rows: a joint row at the joint tone, lit lip above it
    for y in (7, 15):
        for x in range(16):
            T[y, x] = 1 if rng.random() > .2 else 2
            T[y - 1, x] = min(6, T[y - 1, x] + 1)
    # chips: a few flutes lose a pixel (a tone under) in the middle of a drum, never in a line
    for (x, y) in ((1, 3), (6, 4), (9, 11), (14, 12), (4, 10)):
        T[y, x] = max(2, T[y, x] - 1)
    # body grain: sparse vertical two pixel runs one tone over or under
    for _ in range(14):
        x, y = rng.randrange(16), rng.randrange(16)
        if y not in (6, 7, 14, 15) and 3 <= T[y, x] <= 4:
            T[y, x] += rng.choice([-1, 1])
            T[(y + 1) % 16, x] = T[y, x]
    img = rgb(pal, T)
    # joint colour at 0.68 of the body
    m = np.clip(pal[3] * .68, 0, 255)
    for y in (7, 15):
        for x in range(16):
            if T[y, x] in (1, 2):
                img[y, x] = m if T[y, x] == 1 else m * 1.1
    return img


def nightstone():
    pal = K.ramp("#2c3050", "#0a0c1c", "#7480b4", 1.0 * K.KB)
    f = noise(201, 4) * .6 + noise(202, 8) * .4
    T = quant(f, [.3, .75]) + 2              # tones 2, 3, 4
    img = rgb(pal, T)
    # a soft sheen: where the noise is highest, one pixel of the lit tone, in short horizontal pairs
    stars = ((2, 3, "a"), (9, 1, "b"), (13, 6, "a"), (5, 9, "a"), (11, 12, "b"), (1, 14, "a"), (7, 15, "a"))
    for (x, y, k) in stars:
        img[y, x] = K.h2c("#b8c4f0" if k == "b" else "#7e8cc8")
    img[3, 3] = pal[5]
    img[1, 10] = pal[5]
    img[12, 12] = pal[5]
    return img


def mirror():
    pal = K.ramp("#c4d2e6", "#5a6e8c", "#ffffff", .75 * K.KB)
    T = np.zeros((16, 16), int)
    for y in range(16):
        for x in range(16):
            d = (x + y) % 16
            T[y, x] = 3 if d < 7 else (4 if d < 11 else (3 if d < 14 else 2))
    for y in range(16):
        for x in range(16):
            d = (x + y) % 16
            if d == 8:
                T[y, x] = 6                      # the glint
            elif d == 7:
                T[y, x] = 5
            elif d == 13:
                T[y, x] = 2 if (x + 3 * y) % 5 else 3    # a broken shade twin
    # a second, shorter glint, wrapping
    for y in range(16):
        for x in range(16):
            if (x + y) % 16 == 2 and 3 <= x <= 8:
                T[y, x] = 5
    return rgb(pal, T)


BUILD = {"howl_stone_bottom": howl_cracked, "crypt_slab": slab, "decor_marble": marble, "crypt_column": column, "polished_nightstone": nightstone, "mirrorstone": mirror}


def main():
    a = sys.argv[1:]
    out = BLOCK
    if "--out" in a:
        i = a.index("--out")
        out = Path(a[i + 1])
        del a[i:i + 2]
        out.mkdir(parents=True, exist_ok=True)
    for n in a or list(BUILD):
        Image.fromarray(finish(BUILD[n]()), "RGB").convert("RGBA").save(out / f"{n}.png")
        print("wrote", n)


if __name__ == "__main__":
    main()
