"""The Hall of Oaths: art and data for the pocket dimension where a bound player picks a bloodline.

Writes the thirteen oath altars (a 3D model per bloodline: stone altar, banner cloth in the clan
colour, two candles, a floating emblem gem), the return stone, and the dimension, dimension type
and biome of `noctis:hall`. Altars and the stone face north in the model; the blockstate rotates
them. Colours come from tools/palette.py.
"""
import copy
import json
import math
from pathlib import Path
from PIL import Image

import palette

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / 'src/main/resources'
A, D = RES / 'assets/noctis', RES / 'data/noctis'
LINES = list(palette.LINES)
REG = {'stone': (0, 0), 'dark': (4, 0), 'cloth': (8, 0), 'trim': (12, 0),
       'wax': (0, 4), 'flame': (4, 4), 'gem': (8, 4), 'rune': (12, 4)}


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def region_pixels(base, pattern, hi=.3, lo=.4):
    out = {}
    for y, row in enumerate(pattern):
        for x, k in enumerate(row):
            out[(x, y)] = mix(base, (255, 255, 255), hi) if k == '2' else mix(base, (0, 0, 0), lo) if k == '0' else base
    return out


def texture(line):
    p = palette.LINES[line]
    stone = mix((96, 92, 100), rgb(p['second']), .25)
    if line == 'bjorn':                                              # dressed grey stone, not tinted by the oak
        stone = (118, 124, 133)
    atlas = Image.new('RGBA', (16, 16))
    px = atlas.load()

    def put(name, base, pattern, hi=.3, lo=.4):
        x0, y0 = REG[name]
        for (x, y), c in region_pixels(base, pattern, hi, lo).items():
            px[x0 + x, y0 + y] = c + (255,)

    put('stone', stone, ['1121', '1011', '2110', '1112'])
    if line == 'bjorn':                                              # oak boards, grain running across
        put('dark', rgb(p['second']), ['1121', '0000', '2212', '1111'], .3, .45)
    else:
        put('dark', mix(stone, (0, 0, 0), .45), ['1121', '1011', '2110', '1112'], .2, .4)
    put('cloth', rgb(p['dominant']), ['2111', '1211', '1121', '1112'], .25, .35)
    put('trim', rgb(p['accent']), ['2110', '1101', '1011', '0112'], .4, .4)
    put('wax', (238, 228, 205), ['2110', '2110', '2110', '2110'], .2, .25)
    light = rgb(p['light'])
    put('flame', mix(light, (255, 255, 255), .55), ['0110', '1221', '1221', '0110'], .35, .5)
    put('gem', rgb(p['dominant']), ['2110', '1210', '1100', '0000'], .6, .5)
    put('rune', rgb(p['light']), ['1221', '2112', '2112', '1221'], .5, .3)
    return atlas


def uv(region):
    x, y = REG[region]
    return [x + .25, y + .25, x + 3.75, y + 3.75]


class Model:
    def __init__(self):
        self.elements = []

    def box(self, x0, y0, z0, x1, y1, z1, region, glow=False, top=None):
        faces = {}
        for f in ('north', 'south', 'east', 'west', 'up', 'down'):
            faces[f] = {'uv': uv(top if (top and f == 'up') else region), 'texture': '#all'}
            if glow:
                faces[f]['light_emission'] = 15
        self.elements.append({'from': [x0, y0, z0], 'to': [x1, y1, z1], 'faces': faces})


def altar():
    m = Model()
    m.box(0, 0, 1, 16, 2.5, 15, 'dark', top='stone')                 # plinth step
    m.box(1.5, 2.5, 2, 14.5, 4, 14, 'stone')
    m.box(3, 4, 3.5, 13, 11, 12.5, 'stone')                          # shaft
    m.box(4, 3.6, 2.7, 12, 10.6, 3.5, 'cloth')                       # hanging banner cloth, front (north)
    m.box(4, 3.0, 2.6, 12, 3.8, 3.6, 'trim')                         # fringe
    m.box(4, 10.2, 2.6, 12, 11.0, 3.6, 'trim')                       # rail
    m.box(7.2, 5.5, 2.5, 8.8, 9.0, 2.8, 'trim')                      # emblem stripe
    m.box(0.5, 11, 1.5, 15.5, 13, 14.5, 'dark', top='stone')         # slab top
    m.box(3, 13, 3, 13, 13.4, 13, 'cloth')                           # runner
    m.box(6, 13.4, 6, 10, 14.6, 10, 'trim')                          # gem pedestal
    m.box(6.8, 16.2, 6.8, 9.2, 19.6, 9.2, 'gem', glow=True)          # floating emblem gem
    m.box(7.4, 19.6, 7.4, 8.6, 21.2, 8.6, 'gem', glow=True)
    m.box(7.4, 14.6, 7.4, 8.6, 16.2, 8.6, 'rune', glow=True)          # glowing stem
    for cx in (2.5, 13.5):                                            # candles
        m.box(cx - 1.1, 13, 2.5 - 1.1 + 1.1 + 1.6, cx + 1.1, 14, 2.5 + 1.1 + 1.6, 'trim')
        m.box(cx - .7, 14, 2.5 - .7 + 1.6, cx + .7, 17.6, 2.5 + .7 + 1.6, 'wax')
        m.box(cx - .6, 17.6, 2.5 - .6 + 1.6, cx + .6, 19.6, 2.5 + .6 + 1.6, 'flame', glow=True)
    return m


def altar_bjorn():
    """Bjornheim Hold: a stone-and-oak hearth table. Two stone piers carry a bronze-studded oak slab, a woad banner with a bronze
    rune knot hangs between them, two candles in bronze cups and the floating emblem gem. Faces north like the others."""
    m = Model()
    m.box(0, 0, 1, 16, 2.5, 15, 'stone')                              # stone plinth
    m.box(1, 2.5, 2.4, 4, 11, 13.6, 'stone')                          # piers
    m.box(12, 2.5, 2.4, 15, 11, 13.6, 'stone')
    m.box(.6, 5, 2.1, 1.6, 6, 13.9, 'trim')                           # bronze straps round the piers
    m.box(14.4, 5, 2.1, 15.4, 6, 13.9, 'trim')
    m.box(4, 2.5, 3.2, 12, 10.5, 12.5, 'dark')                        # oak panel between the piers
    m.box(4.4, 3.2, 2.7, 11.6, 10.5, 3.2, 'cloth')                    # woad banner, front (north)
    m.box(4.4, 2.6, 2.6, 11.6, 3.4, 3.3, 'trim')                      # bronze fringe
    m.box(4, 10, 2.5, 12, 11, 3.5, 'trim')                            # bronze rail
    m.box(7.4, 5, 2.5, 8.6, 9, 2.7, 'trim')                           # rune knot: bar, cross bar and four lobes
    m.box(6, 6.4, 2.5, 10, 7.6, 2.7, 'trim')
    for x in (5.6, 9.2):
        for y in (4.6, 8.2):
            m.box(x, y, 2.5, x + 1.2, y + 1.2, 2.7, 'trim')
    m.box(.5, 11, 1.5, 15.5, 13, 14.5, 'dark')                        # oak slab top
    for x, z in ((.3, 1.3), (13.7, 1.3), (.3, 12.7), (13.7, 12.7)):  # bronze corner studs
        m.box(x, 10.8, z, x + 2, 13.2, z + 2, 'trim')
    m.box(3, 13, 3, 13, 13.4, 13, 'cloth')                            # woad runner
    m.box(6, 13.4, 6, 10, 14.6, 10, 'trim')                           # gem pedestal
    m.box(6.8, 16.2, 6.8, 9.2, 19.6, 9.2, 'gem', glow=True)           # floating emblem gem
    m.box(7.4, 19.6, 7.4, 8.6, 21.2, 8.6, 'gem', glow=True)
    m.box(7.4, 14.6, 7.4, 8.6, 16.2, 8.6, 'rune', glow=True)
    for cx in (2.5, 13.5):                                            # candles in bronze cups
        m.box(cx - 1.1, 13, 2.5 - 1.1 + 1.1 + 1.6, cx + 1.1, 14, 2.5 + 1.1 + 1.6, 'trim')
        m.box(cx - .7, 14, 2.5 - .7 + 1.6, cx + .7, 17.6, 2.5 + .7 + 1.6, 'wax')
        m.box(cx - .6, 17.6, 2.5 - .6 + 1.6, cx + .6, 19.6, 2.5 + .6 + 1.6, 'flame', glow=True)
    return m


def stone():
    m = Model()
    m.box(3, 0, 3, 13, 2, 13, 'dark', top='stone')
    m.box(4.5, 2, 4.5, 11.5, 12, 11.5, 'stone')
    m.box(5.5, 12, 5.5, 10.5, 14.5, 10.5, 'stone')
    for z0, z1 in ((4.3, 4.5), (11.5, 11.7)):                          # glowing arrow runes, both faces
        m.box(7, 5, z0, 9, 10, z1, 'rune', glow=True)
        m.box(6, 7.5, z0, 10, 9, z1, 'rune', glow=True)
    return m


def put(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding='utf-8')


def icon(line):
    p = palette.LINES[line]
    im = Image.new('RGBA', (16, 16))
    px = im.load()
    stone_c = mix((110, 106, 114), rgb(p['second']), .25)
    cloth = rgb(p['dominant'])
    gem = mix(rgb(p['light']), (255, 255, 255), .3)
    outline = mix(stone_c, (0, 0, 0), .75)
    for x in range(2, 14):
        for y in range(12, 15):
            px[x, y] = mix(stone_c, (0, 0, 0), .35) + (255,)
    for x in range(3, 13):
        for y in range(7, 12):
            px[x, y] = stone_c + (255,)
    for x in range(5, 11):
        for y in range(8, 12):
            px[x, y] = cloth + (255,)
    for x in range(1, 15):
        px[x, 6] = mix(stone_c, (255, 255, 255), .15) + (255,)
        px[x, 5] = mix(stone_c, (0, 0, 0), .25) + (255,)
    for x in (4, 11):
        for y in (2, 3):
            px[x, y] = (238, 228, 205, 255)
        px[x, 1] = mix(rgb(p['light']), (255, 255, 255), .6) + (255,)
    for dx, dy in ((7, 2), (8, 2), (7, 3), (8, 3), (7, 4), (8, 4)):
        px[dx, dy] = gem + (255,)
    px[7, 1] = mix(gem, (255, 255, 255), .5) + (255,)
    for x in range(16):
        for y in range(16):
            if px[x, y][3] == 0 and any(0 <= x + dx < 16 and 0 <= y + dy < 16 and px[x + dx, y + dy][3] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                px[x, y] = outline + (255,)
    return im


def main():
    lang_path = A / 'lang/en_us.json'
    lang = json.loads(lang_path.read_text(encoding='utf-8'))
    model = altar()
    models = {'bjorn': altar_bjorn()}
    rotations = {'north': 0, 'east': 90, 'south': 180, 'west': 270}
    for line in LINES:
        bid = f'{line}_oath_altar'
        texture(line).save(A / f'textures/block/{bid}.png')
        if not (Path(__file__).with_name('tex11_lights.py')).exists():  # round eleven draws the item icon by hand (tools/tex11_lights.py)
            icon(line).save(A / f'textures/item/{bid}.png')
        put(A / f'models/block/{bid}.json', {'textures': {'all': f'noctis:block/{bid}', 'particle': f'noctis:block/{bid}'}, 'elements': models.get(line, model).elements})
        put(A / f'blockstates/{bid}.json', {'variants': {f'facing={f}': {'model': f'noctis:block/{bid}', 'y': r} for f, r in rotations.items()}})
        put(A / f'models/item/{bid}.json', {'parent': 'minecraft:item/generated', 'textures': {'layer0': f'noctis:item/{bid}'}})
        put(A / f'items/{bid}.json', {'model': {'type': 'minecraft:model', 'model': f'noctis:item/{bid}'}})
        lang[f'block.noctis.{bid}'] = palette.LINES[line]['name'] + ' Oath Altar'
    # The return stone: neutral stone with a pale rune.
    texture('dawn').save(A / 'textures/block/hall_return_stone.png')
    put(A / 'models/block/hall_return_stone.json', {'textures': {'all': 'noctis:block/hall_return_stone', 'particle': 'noctis:block/hall_return_stone'}, 'elements': stone().elements})
    put(A / 'blockstates/hall_return_stone.json', {'variants': {'': {'model': 'noctis:block/hall_return_stone'}}})
    ic = icon('dawn')
    ic.save(A / 'textures/item/hall_return_stone.png')
    put(A / 'models/item/hall_return_stone.json', {'parent': 'minecraft:item/generated', 'textures': {'layer0': 'noctis:item/hall_return_stone'}})
    put(A / 'items/hall_return_stone.json', {'model': {'type': 'minecraft:model', 'model': 'noctis:item/hall_return_stone'}})
    lang['block.noctis.hall_return_stone'] = 'Return Stone'
    lang_path.write_text(json.dumps(dict(sorted(lang.items())), indent=2, ensure_ascii=False), encoding='utf-8')

    # --- the dimension: a void with a fixed night sky and no weather
    t = json.loads((D / 'dimension_type/gehena.json').read_text(encoding='utf-8'))
    t = copy.deepcopy(t)
    t['has_ceiling'] = False
    t['has_skylight'] = True
    t['has_fixed_time'] = True
    t['ambient_light'] = 0.35
    t['height'] = 128
    t['min_y'] = 0
    t['logical_height'] = 128
    t['monster_spawn_light_level'] = 0
    t['monster_spawn_block_light_limit'] = 0
    a = t['attributes']
    a['minecraft:gameplay/sky_light_level'] = 8.0
    a['minecraft:visual/ambient_light_color'] = '#4a3d6e'
    a['minecraft:visual/sky_color'] = '#080614'
    a['minecraft:visual/fog_color'] = '#140d26'
    a['minecraft:visual/star_brightness'] = 1.0
    a['minecraft:visual/cloud_color'] = '#00000000'
    for k in [k for k in a if 'sun' in k or 'moon' in k or 'sunrise' in k]:
        pass
    put(D / 'dimension_type/hall.json', t)
    put(D / 'dimension/hall.json', {
        'type': 'noctis:hall',
        'generator': {'type': 'minecraft:flat', 'settings': {'biome': 'noctis:hall', 'features': False, 'lakes': False, 'layers': [], 'structure_overrides': []}}})
    # The Hall's biome is self-contained (it used to be cloned from the retired moon_grotto biome, which the Limiar rebuild deleted).
    b = {'effects': {'grass_color': '#2385ae', 'foliage_color': '#2385ae', 'water_color': '#1a5383'}}
    b['carvers'] = []
    b['features'] = [[] for _ in range(11)]
    b['has_precipitation'] = False
    b['temperature'] = 0.5
    b['downfall'] = 0.0
    b['spawners'] = {k: [] for k in ('monster', 'creature', 'ambient', 'axolotls', 'underground_water_creature', 'water_creature', 'water_ambient', 'misc')}
    b['spawn_costs'] = {}
    b['creature_spawn_probability'] = 0.0
    b['attributes'] = {'minecraft:visual/sky_color': '#080614', 'minecraft:visual/fog_color': '#140d26'}
    put(D / 'worldgen/biome/hall.json', b)
    print('hall assets written:', len(LINES), 'altars')


if __name__ == '__main__':
    main()
