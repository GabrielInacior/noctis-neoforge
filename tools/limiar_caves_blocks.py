"""The blocks of the Limiar's caves (docs/LIMIAR.md, "Caves"): five blocks that exist nowhere else, drawn pixel by pixel from rules and seeds.

Run from the repository root:  python tools/limiar_caves_blocks.py [--sheet PATH]   (generate.py runs it after limiar_forest2.py)

  rooted_loam         loam laced with the pale roots of the forest above: the wall of the Silverroot Hollows
  moonlime            a pale limestone in wavy strata with fossil spirals: the wall of the Moonshaft Caverns
  silver_root         a strand of silver root hanging from a ceiling, a teal bead on each tip (cross model, drops with shears or silk touch)
  moon_crystal        a bundle of five lilac prisms that lean away from each other, a real 3D model (not two crossed quads), light 9
  moon_crystal_block  faceted lilac crystal with a teal vein, light 8

Nothing is a recolour of Gehena's crystals or stones: the crystal has a different silhouette (prisms with chamfered tips), a different palette (lilac and teal)
and different drops (spirit quartz). Writes textures, models, blockstates, items, loot tables, tags (read-merge-write) and the English and Brazilian names.
The Java side is br.noctis.Limiar.init. Idempotent.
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
no = F.no


def hx(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


def ramp(*cs):
    return [hx(c) for c in cs]


def put(im, x, y, c):
    if 0 <= x < N and 0 <= y < N:
        im.putpixel((x, y), c)


# ------------------------------------------------------------------ rooted loam
def rooted_loam():
    """Calm earth with a few pale roots running down it. Low contrast between neighbours (two close tones with soft clumps), roots as short vertical strands that jog by a pixel, a shadow
    pixel beside each, a speck of pale mould. A wall of this reads as packed earth with roots in it, never as a pattern."""
    rnd = random.Random(7101)
    loam = ramp('#3d3347', '#473b50', '#514457', '#5b4d60', '#665668')
    # soft clumps: a coarse field of tones, each 3x3 cell nudged by one step
    coarse = [[rnd.choice((1, 2, 2, 3, 3)) for _ in range(6)] for _ in range(6)]
    im = Image.new('RGBA', (N, N))
    for y in range(N):
        for x in range(N):
            t = coarse[(y * 6) // N][(x * 6) // N] + (1 if rnd.random() < .12 else -1 if rnd.random() < .14 else 0)
            im.putpixel((x, y), loam[max(0, min(4, t))])
    root = ramp('#6a6080', '#8a82a2', '#a9a2c2')
    shade = hx('#352b3e')
    for x0, y0, ln in ((3, 1, 8), (9, 6, 9), (13, 0, 6)):
        x = x0
        pts = []
        for i in range(ln):
            y = (y0 + i) % N
            if i and rnd.random() < .28:
                x = (x + rnd.choice((-1, 1))) % N
            pts.append((x, y))
        for x_, y_ in pts:
            put(im, (x_ + 1) % N, y_, shade)
        for i, (x_, y_) in enumerate(pts):
            put(im, x_, y_, root[1] if i % 3 else root[2])
        x_, y_ = pts[len(pts) // 2]                       # one hair root off the strand
        put(im, (x_ - 1) % N, (y_ + 1) % N, root[0])
        put(im, (x_ - 2) % N, (y_ + 2) % N, root[0])
    for _ in range(2):                                     # the mould that feeds on them
        put(im, rnd.randrange(N), rnd.randrange(N), hx('#6fc4b0'))
    return im


# ------------------------------------------------------------------ moonlime
def moonlime():
    rnd = random.Random(7102)
    tones = ramp('#8a869e', '#9a97ae', '#a8a5bb', '#b8b4c8', '#c8c4d6', '#d8d4e2')
    im = Image.new('RGBA', (N, N))
    # strata: wavy horizontal bands, each a tone, the waves wrapping so the block tiles
    phase = [rnd.random() * 6.28 for _ in range(3)]
    for y in range(N):
        for x in range(N):
            wave = 1.1 * math.sin(x / N * 6.283 + phase[0]) + .6 * math.sin(x / N * 12.566 + phase[1])
            band = (y + wave) / 2.6
            i = int(math.floor(band)) % 5
            frac = band - math.floor(band)
            t = [2, 3, 1, 4, 2][i] + (1 if frac > .72 else -1 if frac < .12 else 0) + (1 if rnd.random() < .12 else 0) - (1 if rnd.random() < .08 else 0)
            im.putpixel((x, y), tones[max(0, min(5, t))])
    # a thin dark seam where a stratum ends, a notch pixel beneath
    seam = hx('#76728c')
    for _ in range(3):
        x0, y0 = rnd.randrange(N), rnd.randrange(N)
        for k in range(rnd.randint(4, 7)):
            put(im, x0 + k, y0 + (k // 3) % 2, seam)
    # fossil spirals: three small curls, a ring of two tones with a pale heart
    for cx, cy in ((3, 4), (11, 11), (13, 2)):
        for dx, dy, t in ((0, -1, 1), (1, -1, 1), (1, 0, 1), (1, 1, 0), (0, 1, 0), (-1, 1, 1), (-1, 0, 5), (0, 0, 5)):
            put(im, cx + dx, cy + dy, tones[t])
    for _ in range(6):   # grit
        put(im, rnd.randrange(N), rnd.randrange(N), tones[5])
    return im


# ------------------------------------------------------------------ silver root (cross model, transparent)
def silver_root():
    rnd = random.Random(7103)
    im = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    dark, mid, lit, hi = ramp('#2e2838', '#4c4462', '#6e668a', '#9690b0')       # dark strands: the beads at the tips are the lights, the roots are the shadow they hang in
    bead_c = ramp('#2c8c80', '#6af0d0', '#d8fff4')
    strands = [(3, 11), (8, 15), (12, 9)]
    for x0, ln in strands:
        x = x0
        for y in range(ln):
            if y > 2 and rnd.random() < .3:
                x += rnd.choice((-1, 1))
            x = max(1, min(14, x))
            put(im, x, y, mid)
            put(im, x - 1, y, dark) if y % 2 == 0 else None
            put(im, x + 1, y, lit) if y % 3 == 0 else None
            if y in (1, 2):
                put(im, x, y, lit)
        # a hair-root side branch
        by = rnd.randrange(3, max(4, ln - 4))
        bx = x0 + (1 if rnd.random() < .5 else -1) * 2
        put(im, bx, by + 1, mid)
        put(im, bx + (1 if bx > x0 else -1), by + 2, lit)
        # the bead at the tip
        put(im, x, ln, bead_c[1])
        put(im, x, ln + 1, bead_c[0]) if ln + 1 < N else None
        put(im, x - 1, ln, bead_c[0])
        put(im, x + 1, ln, bead_c[0])
        put(im, x, ln - 1, bead_c[2])
    # the trunk where the roots leave the ceiling: a short grey knot at the top
    for x in range(1, 15):
        put(im, x, 0, mid if x % 2 else lit)
    for x in (2, 6, 9, 12):
        put(im, x, 0, hi)
    return im


# ------------------------------------------------------------------ crystals
CR = ramp('#2c2262', '#44368c', '#6a56bc', '#9482e0', '#bcb0f2', '#e2dcff', '#ffffff')


def prism_tex():
    """The sheet the prisms are cut from, at one texture pixel per model pixel: x 0..3 the front facets (lit, body, body, shaded), x 4..7 the side
    facets one tone darker, x 8..11 the top (lit, a bright heart), x 12..15 the tip bevel. Light toward the tip, a glint and a teal flaw here and there."""
    rnd = random.Random(7104)
    im = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    front, side = [5, 4, 3, 2], [4, 3, 2, 1]
    for y in range(N):
        for x in range(4):
            lift = 1 if y < 5 else 0
            fade = 1 if y > 12 else 0
            for off, cols in ((0, front), (4, side)):
                t = cols[x] + lift - fade + (1 if rnd.random() < .09 else 0) - (1 if rnd.random() < .09 else 0)
                im.putpixel((off + x, y), CR[max(0, min(6, t))])
    for y in range(4):
        for x in range(4):
            heart = 1 if x in (1, 2) and y in (1, 2) else 0
            im.putpixel((8 + x, y), CR[5 + heart])
            im.putpixel((12 + x, y), CR[[5, 4, 4, 3][y]])
    teal = hx('#6af0d0')
    for gx, gy in ((1, 7), (2, 11)):
        im.putpixel((gx, gy), CR[6])
        im.putpixel((gx, gy + 1), teal)
    im.putpixel((5, 9), teal)
    return im


def block_tex():
    rnd = random.Random(7105)
    pts = [(2, 3), (11, 2), (6, 9), (13, 11), (3, 13), (9, 14), (14, 6)]
    im = Image.new('RGBA', (N, N))
    for y in range(N):
        for x in range(N):
            ds = sorted((min(abs(x - px), N - abs(x - px)) ** 2 + min(abs(y - py), N - abs(y - py)) ** 2, i) for i, (px, py) in enumerate(pts))
            d0, i0 = ds[0]
            d1, _ = ds[1]
            edge = math.sqrt(d1) - math.sqrt(d0)
            cell = [2, 4, 3, 5, 2, 3, 4][i0]
            lit = (x - pts[i0][0]) * -.12 + (y - pts[i0][1]) * -.12   # each facet is lit toward its upper left
            t = cell + (1 if lit > .5 else -1 if lit < -.5 else 0)
            if edge < 1.0:
                t -= 2
            im.putpixel((x, y), CR[max(0, min(6, t))])
    # a thin teal vein of spirit light, broken in two
    teal = ramp('#1c6c64', '#3cb8a4', '#8cf4e0')
    for s_ in list(range(0, 5)) + list(range(8, 14)):
        yy = 11 + int(round(1.2 * math.sin(s_ / 2.0)))
        put(im, s_, yy, teal[1])
        if s_ % 3 == 0:
            put(im, s_, yy + 1, teal[0])
            put(im, s_, yy - 1, teal[2])
    for _ in range(5):
        put(im, rnd.randrange(N), rnd.randrange(N), CR[6])
    return im


def item_tex():
    """The inventory sprite of a cluster: a bundle of faceted prisms, the tallest in the middle."""
    im = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    rects = [(6, 2, 4, 13, 4), (2, 6, 3, 9, 3), (11, 5, 3, 10, 3), (4, 9, 2, 6, 2), (9, 9, 2, 6, 2)]   # x, top, w, h, base tone
    for x0, top, w, h, base in sorted(rects, key=lambda r: r[3]):
        for y in range(top, top + h):
            for x in range(x0, x0 + w):
                facet = 0 if x - x0 < max(1, w // 3 + 0) else (2 if x - x0 >= w - max(1, w // 3) else 1)
                t = [base + 1, base, base - 1][facet] + (1 if y - top < 2 else 0)
                put(im, x, y, CR[max(0, min(6, t))])
        put(im, x0 + w // 2, top - 1, CR[5]) if w >= 3 else None
        for x in range(x0, x0 + w):
            put(im, x, top + h, CR[0])
    for gx, gy in ((7, 4), (3, 8), (12, 8)):
        put(im, gx, gy, CR[6])
    put(im, 7, 11, hx('#6af0d0'))
    return im


def prism(x0, z0, x1, z1, h, rot=None):
    """One crystal prism as model elements: a body and a chamfered tip, cut from the sheet at one texture pixel per model pixel. rot = (axis, angle, origin) leans it."""
    w = int(round(x1 - x0))
    d = int(round(z1 - z0))

    def face(u0, v0, u1, v1):
        return {'uv': [u0, v0, u1, v1], 'texture': '#c'}

    def el(a, b, faces):
        e = {'from': list(a), 'to': list(b), 'shade': False, 'light_emission': 9, 'faces': faces}
        if rot:
            e['rotation'] = {'origin': rot[2], 'axis': rot[0], 'angle': rot[1]}
        return e
    hh = min(h, 14)
    body = el((x0, 0, z0), (x1, h, z1), {'north': face(0, 16 - hh, w, 16), 'south': face(0, 16 - hh, w, 16), 'east': face(4, 16 - hh, 4 + d, 16), 'west': face(4, 16 - hh, 4 + d, 16),
                                         'up': face(8, 0, 8 + w, d)})
    tip = el((x0 + .8, h, z0 + .8), (x1 - .8, h + 1.6, z1 - .8), {'north': face(12, 0, 12 + w - 1, 2), 'south': face(12, 0, 12 + w - 1, 2), 'east': face(12, 0, 12 + d - 1, 2),
                                                                 'west': face(12, 0, 12 + d - 1, 2), 'up': face(12, 0, 12 + w - 1, 3)})
    return [body, tip]


def crystal_model():
    elems = []
    elems += prism(6, 6, 10, 10, 12)
    elems += prism(2, 7, 5, 10, 8, rot=('z', 22.5, [3.5, 0, 8.5]))
    elems += prism(11, 5, 14, 8, 9, rot=('z', -22.5, [12.5, 0, 6.5]))
    elems += prism(6, 10, 9, 13, 6, rot=('x', 22.5, [7.5, 0, 11.5]))
    elems += prism(7, 2, 10, 5, 5, rot=('x', -22.5, [8.5, 0, 3.5]))
    return {'parent': 'minecraft:block/block', 'ambientocclusion': False, 'render_type': 'minecraft:cutout',
            'textures': {'particle': no('block/moon_crystal_block'), 'c': no('block/moon_crystal')}, 'elements': elems}


# ------------------------------------------------------------------ writing
NAMES = {'rooted_loam': ('Rooted Loam', 'Barro Enraizado'), 'moonlime': ('Moonlime', 'Calcário Lunar'), 'silver_root': ('Silver Root', 'Raiz de Prata'),
         'moon_crystal': ('Moon Crystal', 'Cristal Lunar'), 'moon_crystal_block': ('Block of Moon Crystal', 'Bloco de Cristal Lunar')}
BLOCKS = list(NAMES)


def cluster_state():
    v = {}
    for facing, rot in (('up', {}), ('down', {'x': 180}), ('north', {'x': 90}), ('east', {'x': 90, 'y': 90}), ('south', {'x': 90, 'y': 180}), ('west', {'x': 90, 'y': 270})):
        v['facing=' + facing] = dict({'model': no('block/moon_crystal')}, **rot)
    return {'variants': v}


def build():
    (TEX / 'block').mkdir(parents=True, exist_ok=True)
    rooted_loam().save(TEX / 'block/rooted_loam.png')
    F.simple_block('rooted_loam', F.cube(no('block/rooted_loam')))
    F.btag('minecraft:mineable/shovel', 'rooted_loam')
    moonlime().save(TEX / 'block/moonlime.png')
    F.simple_block('moonlime', F.cube(no('block/moonlime')), loot=False)
    F.loot_self('moonlime')
    F.btag('minecraft:mineable/pickaxe', 'moonlime')
    silver_root().save(TEX / 'block/silver_root.png')
    F.simple_block('silver_root', F.cross(no('block/silver_root'), emission=8), loot=False)
    F.loot_shears('silver_root')
    F.btag('minecraft:mineable/hoe', 'silver_root')
    F.btag('minecraft:replaceable_by_trees', 'silver_root')
    F.btag('minecraft:sword_efficient', 'silver_root')
    prism_tex().save(TEX / 'block/moon_crystal.png')
    item_tex().save(TEX / 'item/moon_crystal.png')
    F.model('moon_crystal', crystal_model())
    F.state('moon_crystal', cluster_state())
    F.put(A / 'models/item/moon_crystal.json', {'parent': 'minecraft:item/generated', 'textures': {'layer0': no('item/moon_crystal')}})
    F.item_def('moon_crystal', no('item/moon_crystal'))
    F.put(D / 'loot_table/blocks/moon_crystal.json', {'type': 'minecraft:block', 'pools': [{'rolls': 1.0, 'bonus_rolls': 0.0, 'entries': [{'type': 'minecraft:alternatives', 'children': [
        {'type': 'minecraft:item', 'name': no('moon_crystal'), 'conditions': [F.SILK]},
        {'type': 'minecraft:item', 'name': no('spirit_quartz'), 'functions': [
            {'function': 'minecraft:set_count', 'add': False, 'count': {'type': 'minecraft:uniform', 'min': 1.0, 'max': 2.0}},
            {'function': 'minecraft:apply_bonus', 'enchantment': 'minecraft:fortune', 'formula': 'minecraft:ore_drops'}, {'function': 'minecraft:explosion_decay'}]}]}]}],
        'random_sequence': no('blocks/moon_crystal')})
    F.btag('minecraft:mineable/pickaxe', 'moon_crystal', 'moon_crystal_block')
    block_tex().save(TEX / 'block/moon_crystal_block.png')
    F.simple_block('moon_crystal_block', F.cube(no('block/moon_crystal_block'), emission=8), loot=False)
    F.loot_self('moon_crystal_block')
    F.btag('minecraft:crystal_sound_blocks', 'moon_crystal_block')
    F.merge_tags('block', F.BTAGS)
    F.merge_tags('item', F.ITAGS)
    for lang, col in (('en_us', 0), ('pt_br', 1)):
        p = A / 'lang' / (lang + '.json')
        d = json.loads(p.read_text(encoding='utf8'))
        for id, tr in NAMES.items():
            d['block.noctis.' + id] = tr[col]
        p.write_text(json.dumps(d, indent=2, ensure_ascii=False) + '\n', encoding='utf8')


def sheet(out):
    S, pad = 8, 6
    ids = ['rooted_loam', 'moonlime', 'silver_root', 'moon_crystal', 'moon_crystal_block']
    paths = [TEX / 'block' / (i + '.png') for i in ids] + [TEX / 'item/moon_crystal.png']
    im = Image.new('RGBA', (len(paths) * (N * S + pad) + pad, N * S + 2 * pad), (40, 44, 70, 255))
    for i, p in enumerate(paths):
        t = Image.open(p).convert('RGBA').resize((N * S, N * S), Image.NEAREST)
        im.alpha_composite(t, (pad + i * (N * S + pad), pad))
    im.convert('RGB').save(out)


if __name__ == '__main__':
    build()
    if '--sheet' in sys.argv:
        sheet(sys.argv[sys.argv.index('--sheet') + 1])
    print('limiar_caves_blocks:', ', '.join(BLOCKS))
