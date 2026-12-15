"""Hellfire, Gehena's lava: vanilla lava's animated textures recoloured by brightness into a
crimson-to-magenta ramp with pale rose crests, plus the bucket, block data and the lava tag."""
import io, json, zipfile
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / 'src/main/resources'
A, D = RES / 'assets/noctis', RES / 'data'
z = zipfile.ZipFile(next((ROOT / 'build/moddev/artifacts').glob('minecraft-patched-*-merged.jar')))
# Dark clots, deep crimson, magenta glow, rose crest, near-white heat.
RAMP = [(0.00, (34, 2, 18)), (0.30, (92, 6, 40)), (0.55, (178, 16, 72)), (0.75, (236, 52, 132)), (0.90, (255, 140, 200)), (1.00, (255, 228, 240))]


def tone(l):
    for (a, ca), (b, cb) in zip(RAMP, RAMP[1:]):
        if l <= b:
            t = (l - a) / (b - a) if b > a else 0
            return tuple(round(ca[i] + (cb[i] - ca[i]) * t) for i in range(3))
    return RAMP[-1][1]


def recolour(src, dst):
    im = Image.open(io.BytesIO(z.read(src))).convert('RGBA')
    px = im.load()
    lum = [0.2126 * px[x, y][0] + 0.7152 * px[x, y][1] + 0.0722 * px[x, y][2] for y in range(im.height) for x in range(im.width)]
    lo, hi = min(lum), max(lum)
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            l = ((0.2126 * r + 0.7152 * g + 0.0722 * b) - lo) / max(1, hi - lo)
            px[x, y] = tone(l) + (a,)
    dst.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst)


def put(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding='utf-8')


for name, vanilla in (('hellfire_still', 'lava_still'), ('hellfire_flow', 'lava_flow')):
    recolour(f'assets/minecraft/textures/block/{vanilla}.png', A / f'textures/block/{name}.png')
    (A / f'textures/block/{name}.png.mcmeta').write_bytes(z.read(f'assets/minecraft/textures/block/{vanilla}.png.mcmeta'))

# The bucket: vanilla's lava bucket with its lava pixels recoloured.
bucket = Image.open(io.BytesIO(z.read('assets/minecraft/textures/item/lava_bucket.png'))).convert('RGBA')
plain = Image.open(io.BytesIO(z.read('assets/minecraft/textures/item/bucket.png'))).convert('RGBA')
bp, pp = bucket.load(), plain.load()
for y in range(16):
    for x in range(16):
        if bp[x, y][3] and bp[x, y] != pp[x, y]:
            r, g, b, a = bp[x, y]
            bp[x, y] = tone(min(1, (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255 * 1.1)) + (a,)
bucket.save(A / 'textures/item/hellfire_bucket.png')

put(A / 'blockstates/hellfire.json', {'variants': {'': {'model': 'noctis:block/hellfire'}}})
put(A / 'models/block/hellfire.json', {'textures': {'particle': 'noctis:block/hellfire_still'}})
put(A / 'models/item/hellfire_bucket.json', {'parent': 'minecraft:item/generated', 'textures': {'layer0': 'noctis:item/hellfire_bucket'}})
put(A / 'items/hellfire_bucket.json', {'model': {'type': 'minecraft:model', 'model': 'noctis:item/hellfire_bucket'}})
put(D / 'minecraft/tags/fluid/lava.json', {'replace': False, 'values': ['noctis:hellfire', 'noctis:flowing_hellfire']})
lang_path = A / 'lang/en_us.json'
lang = json.loads(lang_path.read_text(encoding='utf-8'))
lang['block.noctis.hellfire'] = 'Hellfire'
lang['item.noctis.hellfire_bucket'] = 'Hellfire Bucket'
lang_path.write_text(json.dumps(dict(sorted(lang.items())), indent=2, ensure_ascii=False), encoding='utf-8')
print('hellfire written')
