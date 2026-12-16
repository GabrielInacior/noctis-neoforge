"""Veilglass Lens: the hand-drawn 16x16 icon, compared against vanilla at 8x.

A round glass in a bronze rim on a short chain loop. The glass is crimson with a pale highlight arc
and a single spark, so it reads as 'a lens that sees through red mist' at inventory size.
"""
import glob
import io
import sys
import zipfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'src/main/resources/assets/noctis/textures/item/veilglass_lens.png'

K = {
    'o': (38, 20, 10),      # outline
    'd': (104, 62, 24),     # rim shadow
    'b': (168, 112, 44),    # rim
    'l': (232, 184, 84),    # rim light
    'g': (84, 16, 42),      # glass deep
    'r': (146, 30, 62),     # glass
    'p': (204, 74, 104),    # glass light
    'w': (252, 218, 228),   # highlight
    'h': (92, 56, 26),      # grip
    'i': (136, 88, 40),     # grip light
}
CX = CY = 6.4
R_OUT, R_IN = 6.3, 4.4


def icon():
    """A magnifying lens: a bronze ring around crimson glass, with a short grip toward the lower right."""
    im = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    px = im.load()
    body = {}
    for y in range(16):
        for x in range(16):
            dx, dy = x - CX, y - CY
            d = (dx * dx + dy * dy) ** .5
            if d <= R_IN:
                u = (dx + dy) / (2 * R_IN)               # -1 upper left .. +1 lower right
                if d < 1.9 and dx < 0 and dy < 0 or (x, y) in ((3, 4), (4, 3)):
                    c = 'w'
                elif u < -.35:
                    c = 'p'
                elif u < .35:
                    c = 'r'
                else:
                    c = 'g'
                body[(x, y)] = c
            elif d <= R_OUT:
                u = (dx + dy) / (2 * R_OUT)
                body[(x, y)] = 'l' if u < -.38 else 'b' if u < .28 else 'd'
    # the grip, a diagonal two pixels wide
    for k in range(0, 5):
        x, y = 11 + k, 11 + k
        for ox, oy, c in ((0, 0, 'i'), (1, 0, 'h'), (0, 1, 'h')):
            if x + ox < 16 and y + oy < 16:
                body[(x + ox, y + oy)] = c
    body[(10, 10)] = 'd'
    body[(11, 10)] = 'd'
    body[(10, 11)] = 'd'
    for pos, c in body.items():
        px[pos] = K[c] + (255,)
    # a one-pixel dark outline around the whole silhouette
    ring = []
    for y in range(16):
        for x in range(16):
            if (x, y) in body:
                continue
            if any((x + dx, y + dy) in body for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                ring.append((x, y))
    for pos in ring:
        px[pos] = K['o'] + (255,)
    return im


def main():
    im = icon()
    im.save(OUT)
    print('wrote', OUT.name)
    if '--sheet' in sys.argv:
        jar = glob.glob(str(ROOT / 'build/moddev/artifacts/minecraft-patched-26*.jar'))[0]
        z = zipfile.ZipFile(jar)
        names = ['spyglass', 'ender_eye', 'clock_00', 'amethyst_shard', 'compass_16']
        sheet = Image.new('RGBA', (16 * 8 * (len(names) + 1) + 70, 16 * 8 + 24), (70, 70, 80, 255))
        for i, n in enumerate(names + ['__ours']):
            if n == '__ours':
                src = im
            else:
                try:
                    src = Image.open(io.BytesIO(z.read(f'assets/minecraft/textures/item/{n}.png'))).convert('RGBA')
                except KeyError:
                    continue
            big = src.resize((src.width * 8, src.height * 8), Image.NEAREST)
            sheet.paste(big, (12 + i * (16 * 8 + 10), 12), big)
        out = Path(sys.argv[sys.argv.index('--sheet') + 1])
        sheet.convert('RGB').save(out)


if __name__ == '__main__':
    main()
