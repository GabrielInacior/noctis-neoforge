"""The Limiar's permanent moon: a large pale disc with soft blue maria, and a halo with a thin silver ring around it (the mirror's rim).

Drawn by SkyClient (client side, after the vanilla sky) with the vanilla additive celestial blend, like the blood moon of Gehena
(tools/blood_moon.py) but nothing like it: silver-blue instead of red, no veins, and the halo is a ring and not only a glow.

    python tools/limiar_moon.py            writes the two textures
    python tools/limiar_moon.py --sheet    also writes docs/gallery/limiar-moon-0.3.png beside the vanilla moon
"""
import io
import math
import random
import sys
import zipfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'src/main/resources/assets/noctis/textures/environment'
RAMP = [(40, 48, 92), (66, 80, 134), (98, 112, 170), (134, 150, 204), (172, 188, 230), (208, 220, 246), (240, 246, 255)]
SIZE = 48
R = 22.5


def noise_field(seed, n=SIZE, cells=6):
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
    maria = noise_field(11, cells=4)
    light = (-0.5, -0.45, 0.74)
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
            v = 0.26 + 0.72 * lam
            v -= 0.20 * max(0.0, maria[y][x] - 0.52) * 4   # the seas, shallow and few: a pale moon
            v -= 0.14 * max(0.0, d2 - 0.8)
            level[y][x] = v
    for cx, cy, cr in [(14, 14, 3), (29, 12, 4), (31, 28, 3), (18, 31, 3), (11, 25, 2), (36, 20, 2), (23, 21, 2), (24, 38, 2), (8, 17, 2)]:
        for y in range(cy - cr - 1, cy + cr + 2):
            for x in range(cx - cr - 1, cx + cr + 2):
                if not (0 <= x < SIZE and 0 <= y < SIZE and inside[y][x]):
                    continue
                dx, dy = x - cx, y - cy
                dd = math.hypot(dx, dy)
                if dd <= cr - 0.4:
                    level[y][x] -= 0.13 + 0.05 * ((dx + dy) / max(1, cr))
                elif dd <= cr + 0.6:
                    level[y][x] += 0.12 if (dx + dy) < 0 else -0.08
    for y in range(SIZE):
        for x in range(SIZE):
            if inside[y][x]:
                step = min(len(RAMP) - 1, max(0, int(round(level[y][x] * (len(RAMP) - 1)))))
                px[x, y] = RAMP[step] + (255,)
    edge = [(x, y) for y in range(SIZE) for x in range(SIZE) if inside[y][x] and any(
        not (0 <= x + dx < SIZE and 0 <= y + dy < SIZE) or not inside[y + dy][x + dx] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    for x, y in edge:
        r, g, b, _ = px[x, y]
        px[x, y] = (r * 70 // 100, g * 70 // 100, b * 72 // 100, 255)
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
            a = (1 - d) ** 2.8 * 0.85
            ring = max(0.0, 1 - abs(d - 0.74) / 0.035)      # the thin silver ring
            a = max(a, ring * 0.55)
            a = round(a * 12) / 12
            px[x, y] = (172, 196, 255, round(a * 170))
    return img


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d, h = disc(), halo()
    d.save(OUT / 'pale_moon.png')
    h.save(OUT / 'pale_halo.png')
    print('pale_moon.png', d.size, 'pale_halo.png', h.size)
    if '--sheet' in sys.argv:
        import glob
        jar = glob.glob(str(ROOT / 'build/moddev/artifacts/minecraft-patched-26*-merged.jar'))[0]
        z = zipfile.ZipFile(jar)
        van = Image.open(io.BytesIO(z.read('assets/minecraft/textures/environment/celestial/moon/full_moon.png'))).convert('RGBA')
        sky = (36, 44, 108, 255)
        sheet = Image.new('RGBA', (32 * 6 + 128 * 3 + 60, 128 * 3 + 20), sky)
        x0 = 10
        for img, scale in ((van, 6), (d, 6), (h, 3)):
            big = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
            base = sheet.crop((x0, 10, x0 + big.width, 10 + big.height))
            bp, sp = base.load(), big.load()
            for yy in range(big.height):
                for xx in range(big.width):
                    r, g, b, a = sp[xx, yy]
                    br, bg, bb, _ = bp[xx, yy]
                    bp[xx, yy] = (min(255, br + r * a // 255), min(255, bg + g * a // 255), min(255, bb + b * a // 255), 255)
            sheet.paste(base, (x0, 10))
            x0 += big.width + 20
        sheet.convert('RGB').save(ROOT / 'docs/gallery/limiar-moon-0.3.png')


if __name__ == '__main__':
    main()
