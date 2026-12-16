"""Gehena's permanent moon: a blood-red disc with maria, craters and veins, and its halo.

Both are drawn by SkyClient (client side, after the vanilla sky) with the vanilla additive celestial
blend, so black adds nothing and the colours stack on the crimson sky. The disc is pixel art at the
same texel density as the vanilla moon (the vanilla one is 32 px for a ~22 degree disc; ours is 48 px
for ~29 degrees).

    python tools/blood_moon.py            writes the two textures
    python tools/blood_moon.py --sheet    also writes a preview next to the vanilla moon
"""
import math
import random
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'src/main/resources/assets/noctis/textures/environment'

# Dark to bright. Pixel-art ramps: few steps, hue shifting toward orange in the light.
RAMP = [(28, 2, 8), (62, 4, 14), (100, 8, 20), (140, 14, 26), (176, 24, 34), (206, 46, 42), (232, 88, 58)]
SIZE = 40
R = 18.5


def noise_field(seed, n=40, cells=6):
    """Smooth value noise, 0..1, as a square list of lists."""
    rnd = random.Random(seed)
    grid = [[rnd.random() for _ in range(cells + 2)] for _ in range(cells + 2)]
    out = [[0.0] * n for _ in range(n)]
    for y in range(n):
        for x in range(n):
            fx, fy = x / n * cells, y / n * cells
            ix, iy = int(fx), int(fy)
            tx, ty = fx - ix, fy - iy
            tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
            a = grid[iy][ix] * (1 - tx) + grid[iy][ix + 1] * tx
            b = grid[iy + 1][ix] * (1 - tx) + grid[iy + 1][ix + 1] * tx
            out[y][x] = a * (1 - ty) + b * ty
    return out


def disc():
    img = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))
    px = img.load()
    c = (SIZE - 1) / 2
    maria = noise_field(7, cells=5)
    grain = noise_field(19, cells=16)
    light = (-0.45, -0.5, 0.74)
    inv = 1 / math.sqrt(sum(v * v for v in light))
    light = tuple(v * inv for v in light)
    level = [[0.0] * SIZE for _ in range(SIZE)]
    inside = [[False] * SIZE for _ in range(SIZE)]
    for y in range(SIZE):
        for x in range(SIZE):
            dx, dy = (x - c) / R, (y - c) / R
            d2 = dx * dx + dy * dy
            if d2 > 1:
                continue
            inside[y][x] = True
            nz = math.sqrt(1 - d2)
            lam = max(0.0, dx * light[0] + dy * light[1] + nz * light[2])
            v = 0.10 + 0.80 * lam
            v -= 0.30 * max(0.0, maria[y][x] - 0.50) * 4   # the dark seas
            v += (grain[y][x] - 0.5) * 0.12                # a little tooth so it never reads as a flat ball
            v -= 0.20 * max(0.0, d2 - 0.78)                # limb darkening
            level[y][x] = v
    # Craters: a lit rim on the sunward side and a shadowed floor, hand-placed for a pleasing spread.
    for cx, cy, cr in [(12, 12, 3), (25, 10, 3), (26, 22, 4), (16, 26, 3), (10, 21, 2), (22, 31, 2), (30, 16, 2), (18, 18, 2), (7, 14, 2), (28, 28, 2)]:
        for y in range(cy - cr - 1, cy + cr + 2):
            for x in range(cx - cr - 1, cx + cr + 2):
                if not (0 <= x < SIZE and 0 <= y < SIZE and inside[y][x]):
                    continue
                dx, dy = x - cx, y - cy
                d = math.hypot(dx, dy)
                if d <= cr - 0.4:
                    level[y][x] -= 0.14 + 0.07 * ((dx + dy) / max(1, cr))
                elif d <= cr + 0.6:
                    level[y][x] += 0.17 if (dx + dy) < 0 else -0.10
    # Veins: a few thin bright branches that wander in from the limb, like the moon is bleeding.
    rnd = random.Random(31)
    veins = set()
    for _ in range(4):
        a = rnd.uniform(0, math.tau)
        x, y = c + math.cos(a) * (R - 1), c + math.sin(a) * (R - 1)
        heading = a + math.pi + rnd.uniform(-.5, .5)
        for _step in range(rnd.randint(10, 17)):
            xi, yi = int(round(x)), int(round(y))
            if 0 <= xi < SIZE and 0 <= yi < SIZE and inside[yi][xi]:
                veins.add((xi, yi))
                if rnd.random() < .18:  # branch
                    bx, by, bh = x, y, heading + rnd.choice([-.9, .9])
                    for _b in range(rnd.randint(3, 6)):
                        bx += math.cos(bh); by += math.sin(bh)
                        bxi, byi = int(round(bx)), int(round(by))
                        if 0 <= bxi < SIZE and 0 <= byi < SIZE and inside[byi][bxi]:
                            veins.add((bxi, byi))
            heading += rnd.uniform(-.45, .45)
            x += math.cos(heading); y += math.sin(heading)
    for y in range(SIZE):
        for x in range(SIZE):
            if not inside[y][x]:
                continue
            v = level[y][x]
            step = min(len(RAMP) - 1, max(0, int(round(v * (len(RAMP) - 1)))))
            col = RAMP[step]
            if (x, y) in veins:
                col = RAMP[min(len(RAMP) - 1, step + 2)]
            px[x, y] = col + (255,)
    # A one-pixel dark limb so the silhouette reads against a bright sky.
    edge = [(x, y) for y in range(SIZE) for x in range(SIZE) if inside[y][x] and any(
        not (0 <= x + dx < SIZE and 0 <= y + dy < SIZE) or not inside[y + dy][x + dx] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    for x, y in edge:
        r, g, b, _ = px[x, y]
        px[x, y] = (r * 55 // 100, g * 55 // 100, b * 55 // 100, 255)
    return img


def halo():
    n = 128
    img = Image.new('RGBA', (n, n), (0, 0, 0, 0))
    px = img.load()
    c = (n - 1) / 2
    for y in range(n):
        for x in range(n):
            d = math.hypot(x - c, y - c) / (n / 2)
            if d >= 1:
                continue
            a = (1 - d) ** 2.4
            a = round(a * 14) / 14   # soft but banded, in keeping with the pixel art
            px[x, y] = (214, 34, 46, round(a * 190))
    return img


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d, h = disc(), halo()
    d.save(OUT / 'blood_moon.png')
    h.save(OUT / 'blood_halo.png')
    print('blood_moon.png', d.size, 'blood_halo.png', h.size)
    if '--sheet' in sys.argv:
        import glob
        import io
        import zipfile
        jar = glob.glob(str(ROOT / 'build/moddev/artifacts/minecraft-patched-26*.jar'))[0]
        z = zipfile.ZipFile(jar)
        van = Image.open(io.BytesIO(z.read('assets/minecraft/textures/environment/celestial/moon/full_moon.png'))).convert('RGBA')
        sky = (92, 12, 30, 255)
        sheet = Image.new('RGBA', (40 * 8 + 32 * 8 + 60, 40 * 8 + 20), sky)
        # vanilla beside ours, same pixel scale, over the Gehena sky colour (additive, as in game)
        for img, ox in ((van, 10), (d, 32 * 8 + 40)):
            big = img.resize((img.width * 8, img.height * 8), Image.NEAREST)
            base = sheet.crop((ox, 10, ox + big.width, 10 + big.height))
            bp, sp = base.load(), big.load()
            for yy in range(big.height):
                for xx in range(big.width):
                    r, g, b, a = sp[xx, yy]
                    br, bg, bb, _ = bp[xx, yy]
                    bp[xx, yy] = (min(255, br + r * a // 255), min(255, bg + g * a // 255), min(255, bb + b * a // 255), 255)
            sheet.paste(base, (ox, 10))
        sheet.convert('RGB').save(Path(sys.argv[sys.argv.index('--sheet') + 1]) if len(sys.argv) > sys.argv.index('--sheet') + 1 else ROOT / 'docs/gallery/blood-moon-0.3.png')


if __name__ == '__main__':
    main()
