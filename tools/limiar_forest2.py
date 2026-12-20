"""The Limiar's forest variety pass (docs/REALMS.md 2d, br.noctis.Forest): seven kinds of leaf, six kinds of forest floor, giant mushrooms and
hanging moss, so that Elder Wood, Moonlit Pinewood, Rootfall Hollow, Fang Thicket and Mist Grove are told apart before a single trunk is seen.

Run from the repository root:  python tools/limiar_forest2.py [--sheet PATH]   (generate.py runs it after limiar_forest.py)

  leaves   amberwood_leaves (broad lobed leaves, gold)      russet_leaves (small ragged leaves, red-brown)   silver_needles (sprays of pine needles)
           duskleaf (long violet ovals with a vein)         plumleaf (dense deep-magenta clumps, glowing spores)
           thornleaf (angular crimson shards)               mistleaf (pale feathery fronds)
  ground   elder_litter (fallen leaves over dark loam)      needle_mat (a mat of needles)       root_mat (a web of roots)
           thorn_litter (black peat with spines and dried leaves)   mist_turf (wet pale grass)   deep_moss (rounded clumps of moss)
  fungi    fungus_stalk and four caps: cap_dusk (violet, glows), cap_ember (red, pale warts), cap_pale (blue-white, glows), cap_amber (golden rings, glows)
  hanging  hang_moss (curtains of green-grey moss, climbable like the moon vine)

Every tile is drawn from stamps and rules, pixel by pixel; nothing is a recolour of another tile. Writes textures, models, blockstates, items, loot,
tags (read-merge-write) and the English and Brazilian Portuguese names. Idempotent.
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


def ramp(*cs):
    return [hx(c) for c in cs]


def shade(rows, t):
    """Pick a tone of a ramp from 0..1."""
    return rows[max(0, min(len(rows) - 1, int(t * len(rows))))]


# ------------------------------------------------------------------ leaf tiles: transparent holes, stamped clumps, dark depth under them
def leaf_tile(seed, tones, stamp, n, hole=.16, depth=None, spark=None):
    rnd = random.Random(seed)
    im = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    cover = [[0] * N for _ in range(N)]
    # depth layer: the dark leaves behind (what you see through the gaps of the front layer)
    for y in range(N):
        for x in range(N):
            if rnd.random() > hole + .12:
                im.putpixel((x, y), tones[rnd.choice((0, 0, 1))])
    for _ in range(n):
        cx, cy = rnd.randrange(N), rnd.randrange(N)
        for px, py, lit in stamp(rnd):
            x, y = (cx + px) % N, (cy + py) % N
            t = .42 + .2 * lit + rnd.random() * .28 + cover[y][x] * .05
            im.putpixel((x, y), shade(tones, min(.99, t)))
            cover[y][x] += 1
    # open the holes last so that the vanilla "see-through" read is kept
    holes = 0
    target = int(N * N * hole)
    while holes < target:
        x, y = rnd.randrange(N), rnd.randrange(N)
        if im.getpixel((x, y))[3]:
            im.putpixel((x, y), (0, 0, 0, 0))
            holes += 1
    if spark:
        pts = [(x, y) for y in range(N) for x in range(N) if im.getpixel((x, y))[3] and rnd.random() < .05]
        for x, y in pts[:3]:
            im.putpixel((x, y), spark)
    return im


def lobed(rnd):          # broad five-pixel leaf with a lit top-left
    pts = [(0, 0, .6), (1, 0, .3), (-1, 0, .9), (0, 1, .2), (0, -1, 1.0), (1, 1, .1), (-1, -1, 1.0)]
    return pts if rnd.random() < .5 else [(-x, y, l) for x, y, l in pts]


def ragged(rnd):         # small teardrop, two wide, three long, tilted
    d = rnd.choice((-1, 1))
    return [(0, 0, .8), (d, 1, .4), (0, 1, .3), (d, 2, .1), (-d, 0, 1.0)]


def spray(rnd):          # needles fanning out of a point
    pts = [(0, 0, 1.0)]
    for a in (-35, -12, 12, 35, 58):
        ang = math.radians(rnd.choice((-1, 1)) * a + rnd.randrange(-6, 7) + 90)
        for k in range(1, 4):
            pts.append((int(round(math.cos(ang) * k)), int(round(-math.sin(ang) * k)), 1.0 - k * .3))
    return pts


def oval(rnd):           # long leaf with a pale vein
    if rnd.random() < .5:
        return [(-2, 0, .5), (-1, 0, 1.0), (0, 0, 1.0), (1, 0, .9), (2, 0, .3), (-1, 1, .2), (0, 1, .2), (1, -1, .8), (0, -1, .7)]
    return [(0, -2, .5), (0, -1, 1.0), (0, 0, 1.0), (0, 1, .9), (0, 2, .3), (1, -1, .2), (1, 0, .2), (-1, 1, .8), (-1, 0, .7)]


def clump(rnd):          # dense round clump
    return [(x, y, 1.0 - (x + y + 2) * .18) for x in (-1, 0, 1) for y in (-1, 0, 1)] + [(2, 0, .2), (0, 2, .2)]


def shard(rnd):          # a thin angular blade with a hooked tip
    d = rnd.choice((-1, 1))
    return [(0, 0, .5), (d, -1, .8), (2 * d, -2, 1.0), (2 * d, -3, 1.2), (0, 1, .2), (-d, 2, .1), (d, 0, .4)]


def frond(rnd):          # a feathery stem with barbs
    pts = [(0, k, .8) for k in range(-2, 3)]
    for k in (-1, 1):
        pts += [(-1, k, .5), (1, k, 1.0)]
    return pts


LEAVES = {
    'amberwood_leaves': (6101, ramp('#4a2a10', '#7a4a16', '#a8741e', '#cf9a2c', '#e8c24a', '#f6e08a'), lobed, 11, .14, None),
    'russet_leaves': (6102, ramp('#3a1410', '#64241a', '#8e3a22', '#b8582a', '#d98038', '#eeb060'), ragged, 15, .17, None),
    'silver_needles': (6103, ramp('#161e32', '#2a3a58', '#48608a', '#7a94b8', '#b4c8e0', '#eef4fa'), spray, 9, .18, None),
    'duskleaf': (6104, ramp('#1c1236', '#34205a', '#503484', '#7452ac', '#9e7ad0', '#d2b8f2'), oval, 12, .15, None),
    'plumleaf': (6105, ramp('#220c2a', '#42144e', '#691e72', '#932c92', '#bd48b4', '#e88ad8'), clump, 7, .12, hx('#ffd0f4')),
    'thornleaf': (6106, ramp('#1a080c', '#3a0e16', '#661a24', '#962634', '#c43c48', '#f07a6e'), shard, 12, .2, None),
    'mistleaf': (6107, ramp('#34484a', '#566e6c', '#7c948e', '#a4b8b0', '#cddcd4', '#f0f6f0'), frond, 10, .18, None),
}


# ------------------------------------------------------------------ ground tiles
def base_noise(rnd, tones, sx=1.0):
    im = Image.new('RGBA', (N, N))
    for y in range(N):
        for x in range(N):
            im.putpixel((x, y), tones[min(len(tones) - 1, int(rnd.random() ** 1.6 * len(tones)))])
    return im


def put(im, x, y, c):
    im.putpixel((x % N, y % N), c)


def elder_litter():
    rnd = random.Random(6201)
    loam = ramp('#16100c', '#241a12', '#33261a')
    leaf = [ramp('#7a4a16', '#a8741e', '#cf9a2c'), ramp('#5a2418', '#8e3a22', '#b8582a'), ramp('#6a5a22', '#948436', '#b8a84a')]
    im = base_noise(rnd, loam)
    for _ in range(24):
        cx, cy = rnd.randrange(N), rnd.randrange(N)
        pal = rnd.choice(leaf)
        horiz = rnd.random() < .5
        for k in range(-2, 3):
            for w in (-1, 0, 1):
                if abs(k) == 2 and w != 0:
                    continue
                x, y = (cx + k, cy + w) if horiz else (cx + w, cy + k)
                put(im, x, y, pal[2] if w < 0 else pal[1] if w == 0 else pal[0])
        # the midrib
        for k in range(-1, 2):
            put(im, cx + k if horiz else cx, cy if horiz else cy + k, pal[0])
    for _ in range(4):   # a twig
        x, y = rnd.randrange(N), rnd.randrange(N)
        for k in range(rnd.randint(3, 5)):
            put(im, x + k, y + (k // 2), hx('#4a3626'))
    return im


def needle_mat():
    rnd = random.Random(6202)
    im = base_noise(rnd, ramp('#121826', '#1a2234', '#222c44'))
    cols = ramp('#2f4a6a', '#5a7a9e', '#9ab4d2', '#d6e4f2')
    for _ in range(46):
        x, y = rnd.randrange(N), rnd.randrange(N)
        d = rnd.choice((-1, 1))
        c = cols[rnd.choice((0, 1, 1, 2, 2, 3))]
        for k in range(rnd.randint(3, 4)):
            put(im, x + k, y + d * k, c)
    return im


def root_mat():
    rnd = random.Random(6203)
    im = base_noise(rnd, ramp('#120c1a', '#1a1224', '#24182e'))
    cols = ramp('#3e2a4a', '#5a3e66', '#7a5a86')
    for _ in range(5):
        x, y = rnd.randrange(N), rnd.randrange(N)
        dx, dy = rnd.choice(((1, 0), (0, 1), (1, 1), (1, -1)))
        for k in range(rnd.randint(9, 15)):
            if rnd.random() < .3:
                dx, dy = rnd.choice(((1, 0), (0, 1), (1, 1), (1, -1), (-1, 1)))
            x, y = x + dx, y + dy
            put(im, x, y, cols[1])
            put(im, x + 1, y, cols[0])
            put(im, x, y - 1, cols[2])
    for _ in range(9):
        put(im, rnd.randrange(N), rnd.randrange(N), hx('#3a8a74'))
    return im


def thorn_litter():
    rnd = random.Random(6204)
    im = base_noise(rnd, ramp('#0e080c', '#180d12', '#22121a'))
    red = ramp('#4a1420', '#7a2230', '#a83442')
    bone = ramp('#6a6a72', '#a4a4ae', '#d8d8de')
    for _ in range(18):    # spines: a stem and two sharp points
        x, y = rnd.randrange(N), rnd.randrange(N)
        d = rnd.choice((-1, 1))
        for k in range(3):
            put(im, x + k * d, y - k, bone[1 if k < 2 else 2])
        put(im, x, y, bone[0])
    for _ in range(11):    # dried leaves
        x, y = rnd.randrange(N), rnd.randrange(N)
        for dx, dy, c in ((0, 0, 1), (1, 0, 2), (0, 1, 0), (1, 1, 1), (-1, 0, 0)):
            put(im, x + dx, y + dy, red[c])
    return im


def mist_turf():
    rnd = random.Random(6205)
    im = base_noise(rnd, ramp('#34484a', '#3e5654', '#4a6662'))
    cols = ramp('#6a8a82', '#8eb0a4', '#b8d4c8', '#e6f0ea')
    for _ in range(40):
        x, y = rnd.randrange(N), rnd.randrange(N)
        h = rnd.randint(2, 3)
        for k in range(h):
            put(im, x + (k // 2) * rnd.choice((0, 1)), y - k, cols[min(3, k + rnd.choice((0, 1)))])
    for _ in range(4):    # dew
        put(im, rnd.randrange(N), rnd.randrange(N), hx('#f6fbff'))
    return im


def deep_moss():
    rnd = random.Random(6206)
    pts = [(rnd.randrange(N), rnd.randrange(N)) for _ in range(9)]
    tones = ramp('#143626', '#1f4a34', '#2f6a44', '#4a8a54', '#7ab06a')
    im = Image.new('RGBA', (N, N))
    for y in range(N):
        for x in range(N):
            ds = sorted(min(abs(x - px), N - abs(x - px)) ** 2 + min(abs(y - py), N - abs(y - py)) ** 2 for px, py in pts)
            edge = math.sqrt(ds[1]) - math.sqrt(ds[0])
            t = min(1.0, edge / 2.6) * .85 + rnd.random() * .15
            i = max(0, min(4, int(t * 5)))
            im.putpixel((x, y), tones[i])
    return im


def side_of(top, seed, fringe):
    """A turf side: loam below, the top's own colours dripping from the edge."""
    rnd = random.Random(seed)
    im = base_noise(rnd, ramp('#1a120e', '#261a14', '#33241a'))
    for x in range(N):
        depth = rnd.choice((2, 3, 3, 4, 5)) if fringe else 3
        for y in range(depth):
            im.putpixel((x, y), top.getpixel((x, (y + 7) % N)))
    return im


GROUNDS = {
    'elder_litter': (elder_litter, 'Elder Litter', 'Folhiço Ancestral', 6211),
    'needle_mat': (needle_mat, 'Needle Mat', 'Tapete de Agulhas', 6212),
    'root_mat': (root_mat, 'Root Mat', 'Emaranhado de Raízes', 6213),
    'thorn_litter': (thorn_litter, 'Thorn Litter', 'Espinhal Seco', 6214),
    'mist_turf': (mist_turf, 'Mist Turf', 'Relva de Névoa', 6215),
    'deep_moss': (deep_moss, 'Deep Moss', 'Musgo Profundo', 6216),
}


# ------------------------------------------------------------------ giant mushrooms
def stalk():
    rnd = random.Random(6301)
    tones = ramp('#9a8a78', '#b8a894', '#d4c8b4', '#ece4d2')
    im = Image.new('RGBA', (N, N))
    for x in range(N):
        base = (x * 3 + rnd.randrange(3)) % 5
        for y in range(N):
            t = (2 if base < 2 else 1 if base < 4 else 3) + (1 if (y + x) % 7 == 0 else 0)
            if rnd.random() < .12:
                t -= 1
            im.putpixel((x, y), tones[max(0, min(3, t))])
    for _ in range(3):    # wrinkles across the stem
        x0, y = rnd.randrange(N), rnd.randrange(N)
        for k in range(rnd.randint(4, 7)):
            put(im, x0 + k, y, tones[0])
    return im


def cap(seed, base_tones, spot, spots, ring=None):
    rnd = random.Random(seed)
    im = base_noise(rnd, base_tones)
    if ring:
        for y in range(N):
            for x in range(N):
                r = math.hypot(x - 7.5, y - 7.5)
                if int(r) % 3 == 0:
                    put(im, x, y, ring[int(r) // 3 % len(ring)])
    for _ in range(spots):
        cx, cy = rnd.randrange(N), rnd.randrange(N)
        w = rnd.choice((2, 2, 3))
        for dx in range(w):
            for dy in range(w):
                if w == 3 and dx in (0, 2) and dy in (0, 2):
                    continue
                put(im, cx + dx, cy + dy, spot[0] if dx + dy < w - 1 else spot[1])
    return im


CAPS = {
    'cap_dusk': (cap(6311, ramp('#3a2460', '#4c3080', '#6244a0', '#7a5ac0'), ramp('#d8c4ff', '#a890e0'), 6), 'Dusk Cap', 'Chapéu do Crepúsculo', 9),
    'cap_ember': (cap(6312, ramp('#5a1018', '#7a1a24', '#982834', '#b83a44'), ramp('#f6e8d0', '#d8c0a0'), 8), 'Ember Cap', 'Chapéu de Brasa', 0),
    'cap_pale': (cap(6313, ramp('#8aa0b8', '#a8bcd0', '#c8d8e6', '#e6f0f8'), ramp('#ffffff', '#cce0f4'), 4, ring=ramp('#8aa0b8', '#b4c8dc')), 'Pale Cap', 'Chapéu Pálido', 10),
    'cap_amber': (cap(6314, ramp('#7a4a12', '#a06a1c', '#c8902c', '#e8b848'), ramp('#fff0a8', '#e8c860'), 3, ring=ramp('#8a5a16', '#e8c050', '#b07a20')), 'Amber Cap', 'Chapéu Âmbar', 8),
}


def hang_moss():
    rnd = random.Random(6401)
    ramp_ = ramp('#1e3a2c', '#34604a', '#56886a', '#8cb48a')
    im = Image.new('RGBA', (N, N))
    for x0 in (2, 5, 8, 11, 14):
        ln = rnd.randint(9, 16)
        for y in range(ln):
            x = x0 + (1 if (y // 3) % 2 else 0) * rnd.choice((0, 1))
            c = ramp_[1 if y < 3 else 2 if y < ln - 3 else 3]
            put(im, x, y, c)
            if rnd.random() < .45:
                put(im, x + 1, y, ramp_[0])
            if y % 3 == 1 and rnd.random() < .7:
                put(im, x - 1, y, ramp_[2])
    return im


# ------------------------------------------------------------------ writing
LEAF_NAMES = {'amberwood_leaves': ('Amberwood Leaves', 'Folhas de Âmbar'), 'russet_leaves': ('Russet Leaves', 'Folhas Ruivas'),
              'silver_needles': ('Silver Needles', 'Agulhas de Prata'), 'duskleaf': ('Duskleaf', 'Folha do Crepúsculo'),
              'plumleaf': ('Plumleaf', 'Folha de Ameixa'), 'thornleaf': ('Thornleaf', 'Folha de Espinho'), 'mistleaf': ('Mistleaf', 'Folha de Névoa')}
OTHER = {'fungus_stalk': ('Fungus Stalk', 'Caule de Fungo'), 'hang_moss': ('Hanging Moss', 'Musgo Pendente')}
NEW_BLOCKS = list(LEAVES) + list(GROUNDS) + ['fungus_stalk'] + list(CAPS) + ['hang_moss']


def build():
    (TEX / 'block').mkdir(parents=True, exist_ok=True)
    no = F.no
    for id, (seed, tones, stamp, n, hole, spark) in LEAVES.items():
        leaf_tile(seed, tones, stamp, n, hole, spark=spark).save(TEX / 'block' / (id + '.png'))
        F.simple_block(id, {'parent': 'minecraft:block/leaves', 'render_type': 'minecraft:cutout_mipped', 'textures': {'all': no('block/' + id)}}, loot=False)
        F.loot_leaves(id)
        F.btag('minecraft:leaves', id)
        F.itag('minecraft:leaves', id)
        F.btag('minecraft:mineable/hoe', id)
        F.btag('minecraft:replaceable_by_trees', id)
    for id, (fn, en, pt, seed) in GROUNDS.items():
        top = fn()
        top.save(TEX / 'block' / (id + '_top.png'))
        side_of(top, seed, id != 'deep_moss').save(TEX / 'block' / (id + '_side.png'))
        F.model(id, {'parent': 'minecraft:block/cube_bottom_top', 'textures': {'bottom': no('block/gloam_loam'), 'side': no('block/' + id + '_side'), 'top': no('block/' + id + '_top')}})
        F.state(id, {'variants': {'': {'model': no('block/' + id)}}})
        F.item_def(id, no('block/' + id))
        F.loot_self(id)
        F.btag('minecraft:mineable/shovel', id)
    stalk().save(TEX / 'block/fungus_stalk.png')
    F.simple_block('fungus_stalk', F.cube(no('block/fungus_stalk')))
    F.btag('minecraft:mineable/axe', 'fungus_stalk')
    for id, (im, en, pt, light) in CAPS.items():
        im.save(TEX / 'block' / (id + '.png'))
        F.simple_block(id, F.cube(no('block/' + id)))
        F.btag('minecraft:mineable/axe', id)
    hang_moss().save(TEX / 'block/hang_moss.png')
    F.simple_block('hang_moss', F.cross(no('block/hang_moss')), loot=False)
    F.loot_shears('hang_moss')
    F.btag('minecraft:climbable', 'hang_moss')
    F.btag('minecraft:mineable/hoe', 'hang_moss')
    F.btag('minecraft:replaceable_by_trees', 'hang_moss')
    F.btag('minecraft:sword_efficient', 'hang_moss')
    F.merge_tags('block', F.BTAGS)
    F.merge_tags('item', F.ITAGS)
    names = {**LEAF_NAMES, **OTHER, **{k: v[1:3] for k, v in GROUNDS.items()}, **{k: v[1:3] for k, v in CAPS.items()}}
    for lang, col in (('en_us', 0), ('pt_br', 1)):
        p = A / 'lang' / (lang + '.json')
        d = json.loads(p.read_text(encoding='utf8'))
        for id, tr in names.items():
            d['block.noctis.' + id] = tr[col]
        p.write_text(json.dumps(d, indent=2, ensure_ascii=False) + '\n', encoding='utf8')


def sheet(out):
    S, pad = 8, 6
    cols = 8
    ids = []
    for k in LEAVES:
        ids.append(k)
    for k in GROUNDS:
        ids += [k + '_top', k + '_side']
    ids += ['fungus_stalk'] + list(CAPS) + ['hang_moss']
    rows = (len(ids) + cols - 1) // cols
    im = Image.new('RGBA', (cols * (N * S + pad) + pad, rows * (N * S + pad) + pad), (40, 44, 70, 255))
    for i, n in enumerate(ids):
        t = Image.open(TEX / 'block' / (n + '.png')).convert('RGBA').resize((N * S, N * S), Image.NEAREST)
        im.alpha_composite(t, (pad + (i % cols) * (N * S + pad), pad + (i // cols) * (N * S + pad)))
    im.convert('RGB').save(out)


if __name__ == '__main__':
    build()
    if '--sheet' in sys.argv:
        sheet(sys.argv[sys.argv.index('--sheet') + 1])
    print('limiar_forest2:', ', '.join(NEW_BLOCKS))
