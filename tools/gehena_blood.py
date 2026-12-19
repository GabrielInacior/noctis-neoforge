"""Blood-stained ground of Gehena (docs/REALMS.md, br.noctis.Flora.BLOOD_GROUND).

Run from the repository root AFTER tools/gehena_ground.py, finish_blocks.py and the texture rounds:  python tools/gehena_blood.py [--sheet]

Gehena is the vampires' world, so the pale biomes (glacier, ivory wastes, mirror lakes, salt flats, dunes) may not keep white, blue or orange ground.
Six new blocks carry their identity. Their tiles are the luminance of the pale block they replace (so the grain and density that the texture rounds
built stay) mapped on a blood ramp, plus hand-placed accents (clots, drops, frost veins) that no recolour of the old block has:

  bloodrime           snow wetted with blood, in drifts: the glacier's surface
  frozen_blood        ice that froze red, with white fracture lines: the glacier's plates and lakes
  stained_bone_sand   bone dust soaked rust-brown: the bone desert (Ivory Wastes), the dried flats
  rust_sand           sand of dried blood, wind-rippled: Penitent Dunes
  crimson_moss        moss that feeds on blood: lake shores, groves, ruins
  rust_sandstone      the rock under the dunes
  stained_ivorite     ivorite the blood has run down: the bone desert's bare rock

Writes textures (+ labPBR maps are not needed), models, blockstates, item definitions, loot tables, tags (read-merge-write) and the English and
Brazilian Portuguese names. Idempotent.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import flora as F  # noqa: E402

A, D, TEX = F.A, F.D, F.TEX

# id: (source tile, ramp 0..5, name, pt_br name)
BLOCKS = {
    'bloodrime': ('rime_snow_block', ['#7c3846', '#9c4c5c', '#bc6a78', '#d8909a', '#ecbcc0', '#fbe6e4'], 'Bloodrime', 'Geada de Sangue'),
    'frozen_blood': ('packed_sorrow_ice', ['#2e050e', '#4e0a18', '#741424', '#9c2232', '#c4404c', '#f0868c'], 'Frozen Blood', 'Sangue Congelado'),
    'stained_bone_sand': ('bone_sand', ['#4a2a28', '#63403a', '#7e5a50', '#9c7a6c', '#b99c8c', '#d2bcae'], 'Stained Bone Sand', 'Areia de Osso Manchada'),
    'stained_ivorite': ('ivorite', ['#3e2220', '#5a332e', '#78463e', '#97635a', '#b88a7c', '#d8b8a8'], 'Stained Ivorite', 'Marfim Manchado'),
    'rust_sand': ('dune_sand', ['#33100e', '#4a1912', '#63241a', '#7e3220', '#9a4328', '#b65a34'], 'Rust Sand', 'Areia Ferrugem'),
    'crimson_moss': ('gravemoss_sod', ['#1a0307', '#2e060d', '#480c15', '#66131f', '#88202e', '#ac3a46'], 'Crimson Moss', 'Musgo Carmesim'),
    'rust_sandstone': ('dunesandstone', ['#2c0e0c', '#431610', '#5b2014', '#762d1b', '#933d25', '#ae5230'], 'Rust Sandstone', 'Arenito Ferrugem'),
}
FALLING = {'stained_bone_sand': 0x8a6a5a, 'rust_sand': 0x7e3220}
SHOVEL = ('bloodrime', 'stained_bone_sand', 'rust_sand', 'crimson_moss')
PICK = ('frozen_blood', 'rust_sandstone', 'stained_ivorite')


def hexrgb(c):
    c = c.lstrip('#')
    return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], float)


CENTER = {'bloodrime': 4.0, 'frozen_blood': 2.5, 'stained_bone_sand': 2.6, 'stained_ivorite': 2.8, 'rust_sand': 2.7, 'crimson_moss': 2.4, 'rust_sandstone': 2.4}
GAIN = {'stained_ivorite': .6, 'bloodrime': .55, 'frozen_blood': .7, 'stained_bone_sand': .6, 'rust_sand': .6, 'crimson_moss': .6, 'rust_sandstone': .6}


def grade(src, ramp, id):
    # the source's own contrast is kept (it was tuned against vanilla): its deviation from the mean moves the tone, a few steps at most
    im = Image.open(TEX / 'block' / (src + '.png')).convert('RGBA')
    a = np.asarray(im).astype(float)
    lum = a[..., 0] * .3 + a[..., 1] * .59 + a[..., 2] * .11
    t = np.clip(CENTER[id] + np.clip((lum - lum.mean()) / max(1.0, lum.std()), -1.8, 1.8) * GAIN[id], 0, 5)
    r = np.array([hexrgb(c) for c in ramp])
    i = np.floor(t).astype(int).clip(0, 4)
    f = (t - i)[..., None]
    # snap to the ramp's own six tones: a tile is painted in six clean steps, like the rest of the ground
    k = np.rint(t).astype(int).clip(0, 5)
    out = r[k]
    return out.astype(np.uint8), np.asarray(im)[..., 3], k


def put(px, x, y, c):
    px[y % 16, x % 16] = hexrgb(c) if isinstance(c, str) else c


def accents(name, px, k, rng):
    """Hand-placed detail of each block, over the graded tile."""
    def spots(n, gap=4):
        pts = []
        for _ in range(400):
            p = (int(rng.integers(16)), int(rng.integers(16)))
            if all(min(abs(p[0] - q[0]), 16 - abs(p[0] - q[0])) + min(abs(p[1] - q[1]), 16 - abs(p[1] - q[1])) >= gap for q in pts):
                pts.append(p)
            if len(pts) == n:
                break
        return pts
    if name == 'bloodrime':  # drops that sank into the snow: a lit rim over a dark core
        for x, y in spots(4, 5):
            put(px, x, y, '#a3182a'); put(px, x + 1, y, '#7a0e1e'); put(px, x, y + 1, '#7a0e1e')
        for x, y in spots(3, 5):
            put(px, x, y, '#d0384a')
    elif name == 'frozen_blood':  # white fracture lines and trapped bubbles
        for x, y in spots(3, 5):
            for i in range(4):
                put(px, x + i, y - i, '#f6c8cc')
                put(px, x + i + 1, y - i, '#c8545e')
        for x, y in spots(2, 6):
            put(px, x, y, '#ffe6e6')
    elif name == 'stained_bone_sand':  # rust clots and ground splinters
        for i, (x, y) in enumerate(spots(7, 4)):
            if i % 2:
                put(px, x, y, '#7a1a22'); put(px, x + 1, y, '#5a1018')
            else:
                put(px, x, y, '#f4ead4'); put(px, x + 1, y + 1, '#8a7a64')
    elif name == 'rust_sand':  # dark clots and a few bright flakes of dried crust
        for i, (x, y) in enumerate(spots(7, 4)):
            if i % 2:
                put(px, x, y, '#22080a'); put(px, x + 1, y, '#3a0e10')
            else:
                put(px, x, y, '#d27a52')
    elif name == 'crimson_moss':  # hairy clumps with bright tips, and a few wet red berries
        for x, y in spots(6, 3):
            put(px, x, y, '#c24c58'); put(px, x, y + 1, '#88202e')
        for x, y in spots(2, 7):
            put(px, x, y, '#ff6a72')
    elif name == 'stained_ivorite':  # blood seeped down the joints of the stone
        for x, y in spots(4, 5):
            for i in range(4):
                put(px, x, y + i, '#6e1a22' if i % 2 == 0 else '#8a2430')
    elif name == 'rust_sandstone':  # strata
        for y0 in (3, 9, 13):
            for x in range(16):
                if (x * 5 + y0 * 3) % 7 < 4:
                    put(px, x, y0, '#3c1410')


def build():
    names = {}
    for id, (src, ramp, en, pt) in BLOCKS.items():
        rgb, alpha, k = grade(src, ramp, id)
        px = rgb.copy()
        accents(id, px, k, F.rng_for('blood:' + id))
        out = Image.fromarray(np.dstack([px, alpha]).astype(np.uint8), 'RGBA')
        p = TEX / 'block' / (id + '.png')
        out.save(p)
        sp = TEX / 'block' / (id + '_s.png')
        if sp.exists():
            sp.unlink()
        F.model(id, {'parent': 'minecraft:block/cube_all', 'textures': {'all': 'noctis:block/' + id}})
        F.state(id, {'variants': {'': {'model': 'noctis:block/' + id}}})
        F.item_def(id, 'noctis:block/' + id)
        F.loot_self(id)
        names[id] = (en, pt)
    F.btag('minecraft:mineable/shovel', *SHOVEL)
    F.btag('minecraft:mineable/pickaxe', *PICK)
    F.btag('minecraft:sand', 'stained_bone_sand', 'rust_sand')
    F.btag('minecraft:enderman_holdable', 'stained_bone_sand', 'rust_sand', 'bloodrime', 'crimson_moss')
    F.itag('minecraft:sand', 'stained_bone_sand', 'rust_sand')
    F.merge_tags('block', F.BTAGS)
    F.merge_tags('item', F.ITAGS)
    for lang, col in (('en_us', 0), ('pt_br', 1)):
        p = A / 'lang' / (lang + '.json')
        d = json.loads(p.read_text(encoding='utf8'))
        for id, tr in names.items():
            d['block.noctis.' + id] = tr[col]
        p.write_text(json.dumps(d, indent=2, ensure_ascii=False) + '\n', encoding='utf8')


def sheet(out):
    base = ['rime_snow_block', 'packed_sorrow_ice', 'bone_sand', 'dune_sand', 'gravemoss_sod', 'dunesandstone']
    S, pad = 10, 6
    im = Image.new('RGB', (6 * (16 * S + pad) + pad, 2 * (16 * S + pad) + pad), (60, 56, 64))
    for i, b in enumerate(base):
        for row, n in enumerate((b, list(BLOCKS)[i])):
            t = Image.open(TEX / 'block' / (n + '.png')).convert('RGBA').resize((16 * S, 16 * S), Image.NEAREST)
            im.paste(t, (pad + i * (16 * S + pad), pad + row * (16 * S + pad)), t)
    im.save(out)


if __name__ == '__main__':
    build()
    if '--sheet' in sys.argv:
        sheet(sys.argv[sys.argv.index('--sheet') + 1] if len(sys.argv) > sys.argv.index('--sheet') + 1 else 'docs/gallery/realms-blood-blocks.png')
    print('gehena_blood: wrote', len(BLOCKS), 'blocks')
