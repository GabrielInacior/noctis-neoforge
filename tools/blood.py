"""Blood, the only liquid of Gehena that is not fire: vanilla water's animated textures recoloured by
brightness into a dark crimson ramp (translucent, glossy), with slow clots drifting through the still
texture, plus the overlay, the bucket (vanilla's water bucket silhouette filled with blood), block data,
the water fluid tag and the lang names. The Java side is br.noctis.Blood.

Run from the repository root:  python tools/blood.py   (needs the patched Minecraft jar under build/moddev)
Writes assets/noctis textures, models, blockstate and item definition, data/minecraft/tags/fluid/water.json
and the block/item names in en_us.json. Idempotent. Review sheet: python tools/blood.py --sheet <png>.
"""
import io, json, sys, zipfile
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / 'src/main/resources'
A, D = RES / 'assets/noctis', RES / 'data'
z = zipfile.ZipFile(next((ROOT / 'build/moddev/artifacts').glob('minecraft-patched-*-merged.jar')))
# Dark clots, venous red, bright arterial crest, wet highlight. Every stop keeps red far above green and blue.
RAMP = [(0.00, (40, 1, 8)), (0.25, (76, 3, 14)), (0.50, (112, 8, 20)), (0.72, (150, 14, 28)), (0.90, (192, 34, 44)), (1.00, (226, 92, 94))]
ALPHA = 226


def tone(l):
    l = max(0.0, min(1.0, l))
    for (a, ca), (b, cb) in zip(RAMP, RAMP[1:]):
        if l <= b:
            t = (l - a) / (b - a) if b > a else 0
            return tuple(round(ca[i] + (cb[i] - ca[i]) * t) for i in range(3))
    return RAMP[-1][1]


def lum(p):
    return 0.2126 * p[0] + 0.7152 * p[1] + 0.0722 * p[2]


def load(path):
    return Image.open(io.BytesIO(z.read(path))).convert('RGBA')


# Clots: dark, slightly elongated blobs on a fixed lattice that drifts one pixel every `step` frames,
# so after 32 frames it has moved a whole tile and the animation loops without a seam.
CLOTS = [(2, 3, 3, 2), (11, 1, 2, 2), (7, 8, 3, 2), (13, 11, 2, 2), (3, 13, 2, 1)]


def clot_mask(w, h, frame, dx, dy, step):
    m = [[0.0] * w for _ in range(h)]
    sx, sy = (frame // step) * dx, (frame // step) * dy
    for tx in range(0, w, 16):
        for ty in range(0, h, 16):
            for cx, cy, cw, ch in CLOTS:
                for j in range(ch):
                    for i in range(cw):
                        x, y = (tx + cx + i + sx) % w, (ty + cy + j + sy) % h
                        edge = (i in (0, cw - 1)) and (j in (0, ch - 1))
                        m[y][x] = max(m[y][x], 0.18 if edge else 0.34)
    return m


def recolour_strip(src, dst, tile_w, dx, dy, step, clots=True):
    im = load(src)
    w, h = im.size
    frames = h // tile_w
    px = im.load()
    values = [lum(px[x, y]) for y in range(h) for x in range(w)]
    sv = sorted(values)
    lo, hi = sv[len(sv) // 50], sv[-len(sv) // 50 - 1]
    out = Image.new('RGBA', (w, h))
    op = out.load()
    for f in range(frames):
        mask = clot_mask(w, tile_w, f, dx, dy, step) if clots else None
        for y in range(tile_w):
            for x in range(w):
                n = max(0.0, min(1.0, (lum(px[x, f * tile_w + y]) - lo) / max(1, hi - lo)))
                # keep the water's wave structure but pull it towards the dark half of the ramp
                n = 0.22 + 0.74 * n
                if mask:
                    n -= mask[y][x]
                op[x, f * tile_w + y] = tone(n) + (ALPHA,)
    dst.parent.mkdir(parents=True, exist_ok=True)
    out.save(dst)
    return out


def put(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding='utf-8')


def build():
    base = 'assets/minecraft/textures/block/'
    recolour_strip(base + 'water_still.png', A / 'textures/block/blood_still.png', 16, 1, 0, 2)
    recolour_strip(base + 'water_flow.png', A / 'textures/block/blood_flow.png', 32, 0, 1, 1)
    (A / 'textures/block/blood_still.png.mcmeta').write_bytes(z.read(base + 'water_still.png.mcmeta'))
    (A / 'textures/block/blood_flow.png.mcmeta').write_bytes(z.read(base + 'water_flow.png.mcmeta'))
    # Overlay (the face between blood and glass): same ramp, no clots.
    ov = load(base + 'water_overlay.png')
    op = ov.load()
    ls = [lum(op[x, y]) for y in range(16) for x in range(16)]
    lo, hi = min(ls), max(ls)
    for y in range(16):
        for x in range(16):
            n = (lum(op[x, y]) - lo) / max(1, hi - lo) if hi > lo else 0.5
            op[x, y] = tone(0.30 + 0.35 * n) + (ALPHA,)
    ov.save(A / 'textures/block/blood_overlay.png')

    # The bucket: vanilla's water bucket, its water pixels recoloured through the blood ramp.
    water = load('assets/minecraft/textures/item/water_bucket.png')
    plain = load('assets/minecraft/textures/item/bucket.png')
    wp, pp = water.load(), plain.load()
    fill = [(x, y) for y in range(16) for x in range(16) if wp[x, y][3] and wp[x, y] != pp[x, y]]
    ls = [lum(wp[x, y]) for x, y in fill]
    lo, hi = min(ls), max(ls)
    for (x, y), l in zip(fill, ls):
        n = (l - lo) / max(1, hi - lo)
        wp[x, y] = tone(0.18 + 0.82 * n) + (255,)
    water.save(A / 'textures/item/blood_bucket.png')

    put(A / 'blockstates/blood.json', {'variants': {'': {'model': 'noctis:block/blood'}}})
    put(A / 'models/block/blood.json', {'textures': {'particle': 'noctis:block/blood_still'}})
    put(A / 'models/item/blood_bucket.json', {'parent': 'minecraft:item/generated', 'textures': {'layer0': 'noctis:item/blood_bucket'}})
    put(A / 'items/blood_bucket.json', {'model': {'type': 'minecraft:model', 'model': 'noctis:item/blood_bucket'}})
    # Blood is water for every rule that asks (boats, swimming, farmland, aquatic mobs, fire).
    put(D / 'minecraft/tags/fluid/water.json', {'replace': False, 'values': ['noctis:blood', 'noctis:flowing_blood']})
    lang_path = A / 'lang/en_us.json'
    lang = json.loads(lang_path.read_text(encoding='utf-8'))
    lang['block.noctis.blood'] = 'Blood'
    lang['item.noctis.blood_bucket'] = 'Blood Bucket'
    lang_path.write_text(json.dumps(dict(sorted(lang.items())), indent=2, ensure_ascii=False), encoding='utf-8')
    print('blood written')


def sheet(path):
    """Review sheet: vanilla water and lava next to blood and hellfire, frames 0 and 16, at 1x and 8x, plus buckets."""
    GREY = (139, 139, 139, 255)
    van = {'water': load('assets/minecraft/textures/block/water_still.png'), 'lava': load('assets/minecraft/textures/block/lava_still.png'),
           'water flow': load('assets/minecraft/textures/block/water_flow.png')}
    tinted = van['water'].copy()
    tp = tinted.load()
    for yy in range(tinted.height):
        for xx in range(tinted.width):
            r, g, b, a = tp[xx, yy]
            tp[xx, yy] = (r * 0x3f // 255, g * 0x76 // 255, b * 0xe4 // 255, a)
    van = {'water (tinted)': tinted, **van}
    mine = {'blood': Image.open(A / 'textures/block/blood_still.png').convert('RGBA'), 'hellfire': Image.open(A / 'textures/block/hellfire_still.png').convert('RGBA'),
            'blood flow': Image.open(A / 'textures/block/blood_flow.png').convert('RGBA')}
    tiles = []
    for name, im in list(van.items()) + list(mine.items()):
        w = im.width
        for f in (0, 8, 16, 24):
            if (f + 1) * w <= im.height:
                tiles.append((name + ' f' + str(f), im.crop((0, f * w, w, f * w + w))))
    cols = 8
    scale = 8
    cell = 32 * scale // 2 + 8
    rows = (len(tiles) + cols - 1) // cols
    big = Image.new('RGBA', (cols * (16 * scale + 8), rows * (16 * scale + 8) + 140), (24, 24, 24, 255))
    for i, (name, t) in enumerate(tiles):
        t16 = t.resize((16, 16), Image.NEAREST) if t.width > 16 else t
        bg = Image.new('RGBA', (16, 16), GREY)
        bg.alpha_composite(t16)
        big.paste(bg.resize((16 * scale, 16 * scale), Image.NEAREST), ((i % cols) * (16 * scale + 8), (i // cols) * (16 * scale + 8)))
    # 1x strip, three rows: vanilla water/lava, blood/hellfire, tiled 3x3 of blood still on black like a lake seen from above.
    y0 = rows * (16 * scale + 8) + 4
    x = 4
    for name in ('water_bucket', 'lava_bucket', 'bucket'):
        b = Image.new('RGBA', (16, 16), GREY)
        b.alpha_composite(load(f'assets/minecraft/textures/item/{name}.png'))
        big.paste(b.resize((64, 64), Image.NEAREST), (x, y0)); x += 72
    for name in ('blood_bucket', 'hellfire_bucket'):
        b = Image.new('RGBA', (16, 16), GREY)
        b.alpha_composite(Image.open(A / f'textures/item/{name}.png').convert('RGBA'))
        big.paste(b.resize((64, 64), Image.NEAREST), (x, y0)); x += 72
    # silhouettes
    for name in ('water_bucket', 'blood_bucket'):
        src = load(f'assets/minecraft/textures/item/{name}.png') if name == 'water_bucket' else Image.open(A / f'textures/item/{name}.png').convert('RGBA')
        sil = Image.new('RGBA', (16, 16), GREY)
        for yy in range(16):
            for xx in range(16):
                if src.getpixel((xx, yy))[3]:
                    sil.putpixel((xx, yy), (0, 0, 0, 255))
        big.paste(sil.resize((64, 64), Image.NEAREST), (x, y0)); x += 72
    # 1x real size
    x += 12
    for im in [van['water'], mine['blood'], van['lava'], mine['hellfire']]:
        t = im.crop((0, 0, 16, 16))
        bg = Image.new('RGBA', (16, 16), GREY)
        bg.alpha_composite(t)
        big.paste(bg, (x, y0)); x += 20
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    big.convert('RGB').save(path)
    print('sheet', path, big.size)


if __name__ == '__main__':
    if '--sheet' in sys.argv:
        sheet(sys.argv[sys.argv.index('--sheet') + 1])
    else:
        build()
