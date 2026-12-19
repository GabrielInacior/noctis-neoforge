"""Grand chandeliers: one oversized 3D block model per bloodline, for cathedrals and great halls.

The model is a single block whose elements reach outside its own 16x16x16 cell (block models may
span -16..32): a hammered octagonal ring three blocks across with twenty-four candles that burn
at full brightness, eight spokes to a central hub, four slanted hanging chains, an inner ring and
a gem pendant. Each bloodline has its own metal, trim, gem and flame from tools/palette.py.
Writes models, blockstates, textures, inventory icons, loot, recipes, lang and tags.
"""
import json
import math
from pathlib import Path
from PIL import Image

import palette
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bjorn_decor as BJ

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / 'src/main/resources'
A, D = RES / 'assets/noctis', RES / 'data'
LINES = list(palette.LINES)

# Atlas: 4x4 pixel regions in a 16x16 texture.
REG = {'metal': (0, 0), 'dark': (4, 0), 'trim': (8, 0), 'gem': (12, 0),
       'wax': (0, 4), 'wax_s': (4, 4), 'flame': (8, 4), 'rim': (12, 4), 'horn': (0, 8)}


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def lum(c):
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]


def colours(line):
    if line == 'bjorn':                 # bronze wheel, oak boards, woad inlay, antler tines, hearth flame
        return dict(metal=rgb(BJ.BRONZE[3]), dark=rgb(BJ.DARK_OAK[2]), trim=rgb(BJ.WOAD[3]), gem=rgb(BJ.WOAD[4]),
                    flame=rgb(palette.LINES[line]['light']), horn=rgb('#cdbb94'))
    p = palette.LINES[line]
    second, accent, dom, light = rgb(p['second']), rgb(p['accent']), rgb(p['dominant']), rgb(p['light'])
    # The metal reads against dark halls: lift very dark plate colours toward the trim.
    metal = second if lum(second) > 70 else mix(second, accent, .45)
    if lum(metal) < 70:
        metal = mix(metal, accent, .3)
    return dict(metal=metal, dark=mix(metal, (0, 0, 0), .55), trim=accent, gem=dom, flame=light)


def texture(line):
    c = colours(line)
    im = Image.new('RGBA', (16, 16))
    px = im.load()

    def fill(name, base, hi, lo, pattern):
        x0, y0 = REG[name]
        for y in range(4):
            for x in range(4):
                k = pattern[y][x]
                px[x0 + x, y0 + y] = (hi if k == 2 else lo if k == 0 else base) + (255,)

    hammer = ['1121', '1011', '2110', '1112']
    fill('metal', c['metal'], mix(c['metal'], (255, 255, 255), .35), mix(c['metal'], (0, 0, 0), .35), [[int(ch) for ch in r] for r in hammer])
    fill('dark', c['dark'], mix(c['dark'], (255, 255, 255), .2), mix(c['dark'], (0, 0, 0), .4), [[int(ch) for ch in r] for r in hammer])
    fill('trim', c['trim'], mix(c['trim'], (255, 255, 255), .45), mix(c['trim'], (0, 0, 0), .4), [[2, 1, 1, 0], [1, 1, 0, 1], [1, 0, 1, 1], [0, 1, 1, 2]])
    fill('gem', c['gem'], mix(c['gem'], (255, 255, 255), .6), mix(c['gem'], (0, 0, 0), .5), [[2, 1, 1, 0], [1, 2, 1, 0], [1, 1, 0, 0], [0, 0, 0, 0]])
    wax = (238, 228, 205)
    fill('wax', wax, (255, 252, 240), mix(wax, (60, 40, 20), .25), [[2, 1, 1, 0], [2, 1, 1, 0], [2, 1, 1, 0], [2, 1, 1, 0]])
    fill('wax_s', mix(wax, (60, 40, 20), .2), wax, mix(wax, (60, 40, 20), .45), [[1, 1, 1, 0]] * 4)
    f = c['flame']
    fill('flame', mix(f, (255, 255, 255), .55), (255, 255, 255), f, [[0, 1, 1, 0], [1, 2, 2, 1], [1, 2, 2, 1], [0, 1, 1, 0]])
    if 'horn' in c:
        fill('horn', c['horn'], mix(c['horn'], (255, 255, 255), .35), mix(c['horn'], (40, 24, 10), .4), [[2, 1, 1, 0], [2, 1, 1, 0], [1, 1, 1, 0], [1, 1, 0, 0]])
    fill('rim', mix(c['trim'], (0, 0, 0), .2), mix(c['trim'], (255, 255, 255), .3), mix(c['trim'], (0, 0, 0), .5), [[2, 2, 2, 2], [1, 1, 1, 1], [1, 1, 1, 1], [0, 0, 0, 0]])
    return im


def face_uv(region):
    x, y = REG[region]
    return [x + .25, y + .25, x + 3.75, y + 3.75]


class Model:
    def __init__(self):
        self.elements = []

    def box(self, x0, y0, z0, x1, y1, z1, region, rot=None, glow=False, top=None):
        faces = {}
        for f in ('north', 'south', 'east', 'west', 'up', 'down'):
            r = top if (top and f == 'up') else region
            faces[f] = {'uv': face_uv(r), 'texture': '#all'}
            if glow:
                faces[f]['light_emission'] = 15
        e = {'from': [round(x0, 3), round(y0, 3), round(z0, 3)], 'to': [round(x1, 3), round(y1, 3), round(z1, 3)], 'faces': faces}
        if rot:
            e['rotation'] = rot
        self.elements.append(e)


def build(bjorn=False):
    m = Model()
    cx = cz = 8.0
    apo = 17.0                          # apothem of the main ring
    seg = 2 * apo * math.tan(math.radians(22.5)) + 1.6
    yr0, yr1 = 5.2, 6.9                 # ring height
    # --- main octagonal ring, eight tangent segments
    for k in range(8):
        th = math.radians(45 * k)
        x, z = cx + apo * math.cos(th), cz + apo * math.sin(th)
        ang = 0 if k % 2 == 0 else (-45 if k in (1, 5) else 45)
        # Axis-aligned sides run along z (k=0,4) or x (k=2,6); diagonals are rotated 45 degrees.
        along_z = k in (0, 4)
        along_x = k in (2, 6)
        if along_z or ang:
            hx, hz = 0.85, seg / 2
        else:
            hx, hz = seg / 2, 0.85
        rot = {'origin': [x, (yr0 + yr1) / 2, z], 'axis': 'y', 'angle': ang} if ang else None
        m.box(x - hx, yr0, z - hz, x + hx, yr1, z + hz, 'metal', rot, top='trim')
        # outer lip in the dark metal
        if along_z:
            m.box(x + (0.85 if k == 0 else -1.55), yr1, z - hz + .6, x + (1.55 if k == 0 else -.85), yr1 + .5, z + hz - .6, 'rim')
        elif along_x:
            m.box(x - hz + .6, yr1, z + (0.85 if k == 2 else -1.55), x + hz - .6, yr1 + .5, z + (1.55 if k == 2 else -.85), 'rim')
    # --- inner ring
    iap = 8.5
    iseg = 2 * iap * math.tan(math.radians(22.5)) + 1.2
    for k in range(8):
        th = math.radians(45 * k)
        x, z = cx + iap * math.cos(th), cz + iap * math.sin(th)
        ang = 0 if k % 2 == 0 else (-45 if k in (1, 5) else 45)
        along_z = k in (0, 4)
        if along_z or ang:
            hx, hz = 0.6, iseg / 2
        else:
            hx, hz = iseg / 2, 0.6
        rot = {'origin': [x, 6.4, z], 'axis': 'y', 'angle': ang} if ang else None
        m.box(x - hx, 5.8, z - hz, x + hx, 7.0, z + hz, 'trim', rot)
    # --- eight spokes from hub to the main ring
    for k in range(8):
        th = math.radians(45 * k)
        ang = 0 if k % 2 == 0 else (45 if k in (1, 5) else -45)
        length = apo - 3.0
        mx = cx + (3.0 + length / 2) * math.cos(th)
        mz = cz + (3.0 + length / 2) * math.sin(th)
        if k in (0, 4):
            m.box(mx - length / 2, 6.0, mz - .55, mx + length / 2, 7.1, mz + .55, 'metal')
        elif k in (2, 6):
            m.box(mx - .55, 6.0, mz - length / 2, mx + .55, 7.1, mz + length / 2, 'metal')
        else:
            rot = {'origin': [mx, 6.5, mz], 'axis': 'y', 'angle': ang}
            m.box(mx - .55, 6.0, mz - length / 2, mx + .55, 7.1, mz + length / 2, 'metal', rot)
    # --- hub, crown and finials
    m.box(5.2, 5.0, 5.2, 10.8, 9.6, 10.8, 'dark', top='trim')
    m.box(4.2, 6.2, 4.2, 11.8, 8.2, 11.8, 'metal')
    m.box(6.2, 9.6, 6.2, 9.8, 11.0, 9.8, 'trim')
    m.box(7.0, 11.0, 7.0, 9.0, 12.4, 9.0, 'metal')
    m.box(7.4, 12.4, 7.4, 8.6, 16.0, 8.6, 'dark')       # top link, the chain above is a block
    # --- four slanted hanging chains from the crown to the ring (tilted 22.5 degrees)
    reach = apo - .4
    for axis, sign in (('z', 1), ('z', -1), ('x', 1), ('x', -1)):
        length = reach / math.cos(math.radians(22.5))
        if axis == 'z':       # runs along x, tilts about z
            x0, x1 = (8, 8 + length) if sign > 0 else (8 - length, 8)
            m.box(x0, 12.2 - .45, 7.55, x1, 12.2 + .45, 8.45, 'dark', {'origin': [8, 12.2, 8], 'axis': 'z', 'angle': 22.5 * sign})
        else:                 # runs along z, tilts about x
            z0, z1 = (8, 8 + length) if sign > 0 else (8 - length, 8)
            m.box(7.55, 12.2 - .45, z0, 8.45, 12.2 + .45, z1, 'dark', {'origin': [8, 12.2, 8], 'axis': 'x', 'angle': -22.5 * sign})
    # --- pendant under the hub: a tapering shaft and a gem
    m.box(6.4, 2.6, 6.4, 9.6, 5.0, 9.6, 'metal')
    m.box(7.0, .4, 7.0, 9.0, 2.6, 9.0, 'trim')
    m.box(6.6, -2.6, 6.6, 9.4, .4, 9.4, 'gem', glow=True)
    m.box(7.2, -3.8, 7.2, 8.8, -2.6, 8.8, 'gem', glow=True)
    # --- candles: sixteen on the main ring (vertices and midpoints), eight on the inner ring
    def candle(x, z, y, h, rim='trim', rot=None):
        m.box(x - 1.15, y, z - 1.15, x + 1.15, y + 1.1, z + 1.15, rim)
        m.box(x - .75, y + 1.1, z - .75, x + .75, y + 1.1 + h, z + .75, 'wax', None, top='wax_s')
        m.box(x - .7, y + 1.1 + h, z - .7, x + .7, y + 1.1 + h + 2.6, z + .7, 'flame', None, glow=True)
    for k in range(8):
        th = math.radians(45 * k)
        candle(cx + apo * math.cos(th), cz + apo * math.sin(th), yr1 + .5, 3.2)
        v = math.radians(45 * k + 22.5)
        rv = apo / math.cos(math.radians(22.5))
        candle(cx + rv * math.cos(v), cz + rv * math.sin(v), yr1, 2.6)
        v2 = math.radians(45 * k + 22.5)
        ri = iap / math.cos(math.radians(22.5))
        candle(cx + ri * math.cos(v2), cz + ri * math.sin(v2), 7.0, 1.8)
    # --- small drip finials under the ring vertices
    for k in range(8):
        v = math.radians(45 * k + 22.5)
        rv = apo / math.cos(math.radians(22.5))
        x, z = cx + rv * math.cos(v), cz + rv * math.sin(v)
        m.box(x - .6, 3.6, z - .6, x + .6, yr0, z + .6, 'trim')
        m.box(x - .35, 2.4, z - .35, x + .35, 3.6, z + .35, 'gem')
    if bjorn:
        antlers(m, cx, cz, apo, yr0, yr1)
    return m


def antlers(m, cx, cz, apo, yr0, yr1):
    """Bjornheim: eight stag antlers swept out and up from the rim of the wheel. A thin beam leans outward as it climbs and
    throws three upright tines; stepped boxes, so it works in the eight directions of the ring."""
    for k in range(8):
        th = math.radians(45 * k)
        ux, uz = math.cos(th), math.sin(th)
        r0 = apo + 1.6
        pts = []
        for s in range(7):
            r, y = r0 + .8 * s, yr0 + .4 + 1.45 * s
            pts.append((cx + r * ux, y, cz + r * uz))
            w = .85 - .05 * s
            m.box(pts[-1][0] - w, y, pts[-1][2] - w, pts[-1][0] + w, y + 1.6, pts[-1][2] + w, 'horn')
        for s, h in ((2, 3.2), (4, 3.8), (6, 3.0)):        # upright tines off the beam
            x, y, z = pts[s]
            ox, oz = -.9 * uz, .9 * ux                      # nudged sideways so the tines fan out
            sign = -1 if s == 2 else 1 if s == 4 else 0
            m.box(x + sign * ox - .45, y + 1.2, z + sign * oz - .45, x + sign * ox + .45, y + 1.2 + h, z + sign * oz + .45, 'horn')
            m.box(x + sign * ox - .3, y + 1.2 + h, z + sign * oz - .3, x + sign * ox + .3, y + 2.0 + h, z + sign * oz + .3, 'horn')
        x, z = cx + (apo + 1.2) * ux, cz + (apo + 1.2) * uz
        m.box(x - 1.4, yr0 - .2, z - 1.4, x + 1.4, yr0 + 1.0, z + 1.4, 'metal')   # bronze collar on the rim
    return m


def put(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding='utf-8')


def icon(line):
    c = colours(line)
    im = Image.new('RGBA', (16, 16))
    px = im.load()
    metal, trim, gem, flame = c['metal'], c['trim'], c['gem'], c['flame']
    outline = mix(c['dark'], (0, 0, 0), .4)
    rows = {
        0: [(7, 8)], 1: [(7, 8)],
        2: [(1, 1), (14, 14), (4, 4), (11, 11), (8, 8)],
        3: [(1, 1), (4, 4), (8, 8), (11, 11), (14, 14)],
        4: [(1, 1), (4, 4), (8, 8), (11, 11), (14, 14)],
        5: [(1, 14)], 6: [(2, 13)], 7: [(6, 9)], 8: [(7, 8)], 9: [(7, 8)], 10: [(7, 8)], 11: [(7, 8)],
    }
    for y in range(2, 5):
        for x in (1, 4, 8, 11, 14):
            px[x, y] = (255, 252, 240, 255) if y > 2 else mix(flame, (255, 255, 255), .5) + (255,)
    for x in range(1, 15):
        px[x, 5] = metal + (255,)
        px[x, 6] = mix(metal, (0, 0, 0), .3) + (255,) if 2 <= x <= 13 else (0, 0, 0, 0)
    for x in (1, 14):
        px[x, 5] = trim + (255,)
    for y in range(0, 5):
        px[7, y] = c['dark'] + (255,) if y < 2 else px[7, y]
    for y in range(6, 12):
        px[7, y] = metal + (255,)
        px[8, y] = mix(metal, (0, 0, 0), .35) + (255,)
    for y in (9, 10):
        px[6, y] = trim + (255,)
        px[9, y] = mix(trim, (0, 0, 0), .35) + (255,)
    px[7, 12] = gem + (255,)
    px[8, 12] = mix(gem, (0, 0, 0), .35) + (255,)
    px[7, 13] = mix(gem, (255, 255, 255), .5) + (255,)
    for x in range(16):
        for y in range(16):
            if px[x, y][3] == 0 and any(0 <= x + dx < 16 and 0 <= y + dy < 16 and px[x + dx, y + dy][3] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                px[x, y] = outline + (255,)
    return im


def main():
    model = build()
    models = {'bjorn': build(True)}
    lang_path = A / 'lang/en_us.json'
    lang = json.loads(lang_path.read_text(encoding='utf-8'))
    pick = []
    for line in LINES:
        bid = f'{line}_grand_chandelier'
        texture(line).save(A / f'textures/block/{bid}.png')
        if not (Path(__file__).with_name('tex11_lights.py')).exists():  # round eleven draws the item icon by hand (tools/tex11_lights.py)
            icon(line).save(A / f'textures/item/{bid}.png')
        put(A / f'models/block/{bid}.json', {'textures': {'all': f'noctis:block/{bid}', 'particle': f'noctis:block/{bid}'}, 'elements': models.get(line, model).elements})
        put(A / f'blockstates/{bid}.json', {'variants': {'': {'model': f'noctis:block/{bid}'}}})
        put(A / f'models/item/{bid}.json', {'parent': 'minecraft:item/generated', 'textures': {'layer0': f'noctis:item/{bid}'}})
        put(A / f'items/{bid}.json', {'model': {'type': 'minecraft:model', 'model': f'noctis:item/{bid}'}})
        put(D / f'noctis/loot_table/blocks/{bid}.json', {
            'type': 'minecraft:block', 'pools': [{'rolls': 1.0, 'bonus_rolls': 0.0, 'entries': [{'type': 'minecraft:item', 'name': f'noctis:{bid}'}],
                                                    'conditions': [{'condition': 'minecraft:survives_explosion'}]}], 'random_sequence': f'noctis:blocks/{bid}'})
        metal = 'minecraft:gold_ingot' if line in ('dawn', 'gunwarden', 'bloodmaw') else 'minecraft:copper_ingot' if line == 'bjorn' else 'minecraft:iron_ingot'
        put(D / f'noctis/recipe/chandeliers/{bid}.json', {
            'type': 'minecraft:crafting_shaped', 'category': 'decorations', 'pattern': ['C#C', 'MLM', 'CCC'],
            'key': {'C': 'minecraft:candle', '#': 'minecraft:iron_chain', 'M': metal, 'L': f'noctis:{line}_lantern'},
            'result': {'id': f'noctis:{bid}', 'count': 1}})
        lang[f'block.noctis.{bid}'] = palette.LINES[line]['name'] + ' Grand Chandelier'
        pick.append(f'noctis:{bid}')
    lang_path.write_text(json.dumps(dict(sorted(lang.items())), indent=2, ensure_ascii=False), encoding='utf-8')
    tag = D / 'minecraft/tags/block/mineable/pickaxe.json'
    data = json.loads(tag.read_text(encoding='utf-8'))
    for v in pick:
        if v not in data['values']:
            data['values'].append(v)
    put(tag, data)
    print(len(model.elements), 'elements per chandelier,', len(LINES), 'bloodlines')


if __name__ == '__main__':
    main()
