"""The Limiar's forest blocks (docs/REALMS.md, br.noctis.Limiar, br.noctis.Forest): Elderwood Log, Moon Fern and Moon Vine.

Run from the repository root:  python tools/limiar_forest.py [--sheet PATH]   (generate.py runs it after the Limiar blocks)

  elderwood_log  the dark, furrowed bark of the Elder trees (giants, Rootfall trees); the rings of a cut trunk on the ends
  moon_fern      a fern of three arching fronds with moon-dust tips: the undergrowth of every Limiar forest
  moon_vine      strands of grey lichen that hang from the crowns; climbable

The art is drawn here, pixel by pixel from a few rules (ridges and furrows, pinnate fronds, drooping strands); no source tile is recoloured.
Writes textures, models, blockstates, item definitions, loot tables, tags (read-merge-write) and the English and Brazilian Portuguese names. Idempotent.
"""
import json
import math
import random
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import flora as F  # noqa: E402

A, D, TEX = F.A, F.D, F.TEX
N = 16


def hx(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


def bark():
    rnd = random.Random(7711)
    ramp = [hx(c) for c in ('#120f16', '#1c1620', '#2e2428', '#433531', '#5a4a42', '#716055')]
    moss = [hx(c) for c in ('#1f3a38', '#2f5650', '#4a7a6c')]
    im = Image.new('RGBA', (N, N))
    ph = [rnd.random() * 6.28 for _ in range(6)]
    centres = [1, 5, 8, 12, 15 - 16]   # ridge centres (the last wraps): the tile repeats sideways
    for y in range(N):
        for x in range(N):
            best = 9
            for k, c in enumerate(centres):
                cc = c + .7 * math.sin(2 * math.pi * y / N + ph[k])
                best = min(best, abs(x - cc), abs(x - cc - N), abs(x - cc + N))
            t = 5.2 - best * 1.8 + (rnd.random() - .5) * .55
            i = max(0, min(5, int(round(t))))
            if y % 5 == (x * 3 + 2) % 5 and best > 1.6 and rnd.random() < .35:
                i = max(0, i - 1)
            im.putpixel((x, y), ramp[i])
    for _ in range(3):   # horizontal cracks across a ridge
        x0, y0 = rnd.randrange(N), rnd.randrange(N)
        for k in range(rnd.randint(3, 5)):
            im.putpixel(((x0 + k) % N, y0 % N), ramp[0])
            if rnd.random() < .5:
                im.putpixel(((x0 + k) % N, (y0 + 1) % N), ramp[1])
    for _ in range(4):   # moss on the north side of the ridges
        x0, y0 = rnd.randrange(N), rnd.randrange(N)
        for dx, dy in ((0, 0), (1, 0), (0, 1), (-1, 0), (2, 1), (1, 1)):
            if rnd.random() < .75:
                im.putpixel(((x0 + dx) % N, (y0 + dy) % N), moss[rnd.choice((0, 1, 1, 2))])
    return im


def rings():
    rnd = random.Random(7712)
    barkc = [hx(c) for c in ('#241d26', '#382c30', '#4e3f3c')]
    wood = [hx(c) for c in ('#5e4838', '#7a5f4a', '#9a7d62', '#b89a7a')]
    im = Image.new('RGBA', (N, N))
    for y in range(N):
        for x in range(N):
            r = math.hypot(x - 7.5, y - 7.5)
            if r > 7.6:
                c = barkc[rnd.randrange(3)]
            elif r > 6.2:
                c = barkc[rnd.choice((1, 2))]
            else:
                ring = int(r * 1.15 + rnd.random() * .6)
                c = wood[3 - min(3, abs(ring % 4 - 1))] if ring % 3 else wood[0]
            im.putpixel((x, y), c)
    return im


def frond(im, ox, oy, ang, length, bend, ramp, tip):
    """A pinnate frond: a stem that curves, leaflets in pairs that shrink toward the tip."""
    x, y, a = float(ox), float(oy), ang
    pts = []
    for s in range(int(length)):
        x += math.cos(a)
        y -= math.sin(a)
        a += bend
        pts.append((x, y, a))
    for k, (px, py, pa) in enumerate(pts):
        t = k / max(1, len(pts) - 1)
        ix, iy = int(round(px)), int(round(py))
        if 0 <= ix < N and 0 <= iy < N:
            im.putpixel((ix, iy), ramp[1])
        if k < 2 or k % 2:
            continue
        ll = 3.0 * math.sin(math.pi * min(1, t * 1.05)) ** .7 + .4
        for side in (-1, 1):
            la = pa + side * (1.05 - .25 * t)
            for j in range(1, int(ll) + 1):
                lx, ly = int(round(px + math.cos(la) * j)), int(round(py - math.sin(la) * j + j * .25))
                if 0 <= lx < N and 0 <= ly < N:
                    im.putpixel((lx, ly), ramp[3] if j == int(ll) and (k + side) % 2 == 0 else ramp[2] if j > 1 else ramp[1])
    if pts:
        ex, ey = int(round(pts[-1][0])), int(round(pts[-1][1]))
        if 0 <= ex < N and 0 <= ey < N:
            im.putpixel((ex, ey), tip)


def fern():
    ramp = [hx(c) for c in ('#10242c', '#1b4046', '#2a6660', '#4f9a86')]
    tip = hx('#cfeee0')
    im = Image.new('RGBA', (N, N))
    frond(im, 8, 15, math.radians(96), 14, -.04, ramp, tip)
    frond(im, 7, 15, math.radians(160), 10, -.16, ramp, tip)
    frond(im, 9, 15, math.radians(22), 10, .16, ramp, tip)
    return im


def vine():
    rnd = random.Random(7713)
    ramp = [hx(c) for c in ('#2e3a52', '#52627c', '#8196ae', '#c8d8e6')]
    im = Image.new('RGBA', (N, N))
    for x0, ph in ((3, 0.4), (8, 2.4), (13, 4.3)):
        for y in range(N):
            x = int(round(x0 + 1.1 * math.sin(2 * math.pi * y / N + ph)))
            im.putpixel((x % N, y), ramp[1])
            im.putpixel(((x + 1) % N, y), ramp[0])
        for j, y in enumerate(range(rnd.randrange(3), N, 4)):   # tufts of lichen: a clump with a drooping tail
            x = int(round(x0 + 1.1 * math.sin(2 * math.pi * y / N + ph)))
            side = -1 if (j + x0) % 2 else 1
            for dx, dy, c in ((side, 0, 2), (2 * side, 1, 2), (side, 1, 3), (side, 2, 1), (2 * side, 2, 1), (side, 3, 0)):
                im.putpixel(((x + dx) % N, (y + dy) % N), ramp[c])
    return im


BLOCKS = {'elderwood_log': ('Elderwood Log', 'Tronco de Madeira-ancestral'), 'moon_fern': ('Moon Fern', 'Samambaia-da-Lua'), 'moon_vine': ('Moon Vine', 'Trepadeira-da-Lua')}


def build():
    (TEX / 'block').mkdir(parents=True, exist_ok=True)
    bark().save(TEX / 'block/elderwood_log.png')
    rings().save(TEX / 'block/elderwood_log_top.png')
    fern().save(TEX / 'block/moon_fern.png')
    vine().save(TEX / 'block/moon_vine.png')
    no = F.no
    F.model('elderwood_log', {'parent': 'minecraft:block/cube_column', 'textures': {'end': no('block/elderwood_log_top'), 'side': no('block/elderwood_log')}})
    F.model('elderwood_log_horizontal', {'parent': 'minecraft:block/cube_column_horizontal', 'textures': {'end': no('block/elderwood_log_top'), 'side': no('block/elderwood_log')}})
    F.state('elderwood_log', {'variants': {'axis=x': {'model': no('block/elderwood_log_horizontal'), 'x': 90, 'y': 90},
                                          'axis=y': {'model': no('block/elderwood_log')}, 'axis=z': {'model': no('block/elderwood_log_horizontal'), 'x': 90}}})
    F.item_def('elderwood_log', no('block/elderwood_log'))
    F.loot_self('elderwood_log')
    for p in ('moon_fern', 'moon_vine'):
        F.simple_block(p, F.cross(no('block/' + p)))
        F.flat_item(p, no('block/' + p))
        F.btag('minecraft:replaceable_by_trees', p)
        F.btag('minecraft:sword_efficient', p)
    F.btag('minecraft:climbable', 'moon_vine')
    F.btag('minecraft:mineable/hoe', 'moon_vine')
    for t in ('logs', 'logs_that_burn'):
        F.btag('minecraft:' + t, 'elderwood_log')
        F.itag('minecraft:' + t, 'elderwood_log')
    F.btag('minecraft:mineable/axe', 'elderwood_log')
    F.itag('noctis:ghostwood_logs', 'elderwood_log')
    F.merge_tags('block', F.BTAGS)
    F.merge_tags('item', F.ITAGS)
    for lang, col in (('en_us', 0), ('pt_br', 1)):
        p = A / 'lang' / (lang + '.json')
        d = json.loads(p.read_text(encoding='utf8'))
        for id, tr in BLOCKS.items():
            d['block.noctis.' + id] = tr[col]
        p.write_text(json.dumps(d, indent=2, ensure_ascii=False) + '\n', encoding='utf8')


def sheet(out):
    S, pad = 12, 8
    ids = ['elderwood_log', 'elderwood_log_top', 'moon_fern', 'moon_vine']
    im = Image.new('RGBA', (len(ids) * (N * S + pad) + pad, N * S + 2 * pad), (40, 44, 70, 255))
    for i, n in enumerate(ids):
        t = Image.open(TEX / 'block' / (n + '.png')).convert('RGBA').resize((N * S, N * S), Image.NEAREST)
        im.alpha_composite(t, (pad + i * (N * S + pad), pad))
    im.convert('RGB').save(out)


if __name__ == '__main__':
    build()
    if '--sheet' in sys.argv:
        sheet(sys.argv[sys.argv.index('--sheet') + 1])
    print('limiar_forest: elderwood_log, moon_fern, moon_vine')
