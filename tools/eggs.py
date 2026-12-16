"""Spawn eggs in vanilla 26.1's template (portrait eggs, see tools/egg_portraits.py): this script collects the creatures
(Fiends.java, Dread.java, Denizens.java, Eggs.java), paints each one from egg_portraits.SPEC / FOLK, writes the icon, the item
model, the item definition and the lang key, and the gallery sheet docs/gallery/eggs-0.3.png (vanilla row on top)."""
import json, re, sys, zlib
from collections import Counter
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / 'src/main/java/br/noctis'
A = ROOT / 'src/main/resources/assets/noctis'
def hexrgb(v):
    return (v >> 16 & 255, v >> 8 & 255, v & 255)


def shade(c, k):
    return tuple(max(0, min(255, round(x * k))) for x in c)


TEX = A / 'textures/entity'


def dominant(png):
    """Two dominant tones of an entity texture, skipping transparency, near-black outlines and near-white."""
    try:
        im = Image.open(TEX / png).convert('RGBA')
    except FileNotFoundError:
        return None
    cnt = Counter()
    for r, g, b, a in im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata():
        l = .3 * r + .59 * g + .11 * b
        if a > 200 and 34 < l < 232:
            cnt[(r >> 3 << 3, g >> 3 << 3, b >> 3 << 3)] += 1
    if not cnt:
        return None
    ranked = [c for c, _ in cnt.most_common(40)]
    first = ranked[0]
    dist = lambda a, b: sum((x - y) ** 2 for x, y in zip(a, b)) ** .5
    second = next((c for c in ranked[1:] if dist(c, first) > 70), None)
    return first, second


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def lum(c):
    return .3 * c[0] + .59 * c[1] + .11 * c[2]


def readable(c):
    """Keep a shell between vanilla's darkest and lightest eggs so the outline and the rim both show."""
    l = lum(c)
    if l < 70:
        c = mix(c, (255, 255, 255), (70 - l) / 200)
    if l > 205:
        c = shade(c, 205 / l)
    return tuple(int(v) for v in c)


eggs = []
fiends = re.findall(r'new Kind\("([a-z_]+)", "([^"]+)", "([^"]*)", [^,]+, [^,]+, [^,]+, [^,]+, (?:true|false), 0x([0-9a-fA-F]+)', (JAVA / 'Fiends.java').read_text(encoding='utf-8'))
for fid, name, rig, col in fiends:
    eggs.append(dict(item=fid + '_spawn_egg', name=name + ' Spawn Egg', tex=rig + '.png', fallback=hexrgb(int(col, 16)), kind='fiend', id=fid))
bosses = re.findall(r'new Kind\((?:T\.n\()?"([^"]+)"\)?, "(boss_[a-z]+)", [^)]*?, 0x([0-9a-fA-F]+), BossEvent', (JAVA / 'Dread.java').read_text(encoding='utf-8'))
eggs_java = (JAVA / 'Eggs.java').read_text(encoding='utf-8')
boss_ids = re.findall(r'"([a-z_]+)"', re.search(r'bossIds = \{([^}]*)\}', eggs_java).group(1))
for (name, rig, col), bid in zip(bosses, boss_ids):
    eggs.append(dict(item=bid + '_spawn_egg', name=name.split(',')[0] + ' Spawn Egg', tex=rig + '.png', fallback=hexrgb(int(col, 16)), kind='boss', id=bid))
factions = re.findall(r'new Faction\("([a-z]+)", (?:T\.n\()?"([^"]+)"', (JAVA / 'Denizens.java').read_text(encoding='utf-8'))
hues = [int(h, 16) for h in re.findall(r'0x([0-9a-fA-F]{6})', re.search(r'factionHue = \{([^}]*)\}', eggs_java).group(1))]
for i, (fid, name) in enumerate(factions):
    eggs.append(dict(item=fid + '_folk_spawn_egg', name=name + ' Folk Spawn Egg', tex=None, fallback=hexrgb(hues[i % len(hues)]), kind='folk', id=fid))

sys.path.insert(0, str(Path(__file__).resolve().parent))
from egg_portraits import BOSSES, FOLK, SPEC, paint  # noqa: E402  the template: one oval, one outline rule, 16 portrait archetypes


def paint_egg(e):
    spec = FOLK[e['id']] if e['kind'] == 'folk' else SPEC[e['id']]
    return paint(spec, e['item'], big=e['id'] in BOSSES)


for e in eggs:
    im = paint_egg(e)
    item = e['item']
    im.save(A / f'textures/item/{item}.png')
    (A / f'models/item/{item}.json').write_text(json.dumps({'parent': 'minecraft:item/generated', 'textures': {'layer0': 'noctis:item/' + item}}), encoding='utf-8')
    (A / f'items/{item}.json').write_text(json.dumps({'model': {'type': 'minecraft:model', 'model': 'noctis:item/' + item}}), encoding='utf-8')
    e['img'] = im

lang_path = A / 'lang/en_us.json'
lang = json.loads(lang_path.read_text(encoding='utf-8'))
for e in eggs:
    lang['item.noctis.' + e['item']] = e['name']
lang['itemGroup.noctis.creatures'] = 'Noctis • Creatures'
lang_path.write_text(json.dumps(dict(sorted(lang.items())), indent=2, ensure_ascii=False), encoding='utf-8')


def gallery():
    """docs/gallery/eggs-0.3.png: vanilla eggs on top, ours labelled, a silhouette row under each group."""
    import io, sys, zipfile
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from ui import Font
    font = Font()
    jar = ROOT / 'build/moddev/artifacts/minecraft-patched-26.1.0.19-beta-merged.jar'
    van = []
    if jar.is_file():
        with zipfile.ZipFile(jar) as z:
            for n in ('creeper', 'zombie', 'skeleton', 'pig', 'cow', 'wolf', 'enderman', 'blaze', 'witch', 'spider', 'slime', 'phantom',
                      'warden', 'villager'):
                van.append(Image.open(io.BytesIO(z.read(f'assets/minecraft/textures/item/{n}_spawn_egg.png'))).convert('RGBA'))
    cols, cw = 14, 66
    rows = (len(eggs) + cols - 1) // cols
    h = 14 + 22 + 22 + rows * 56 + 8
    sheet = Image.new('RGBA', (cols * cw + 8, h), (24, 18, 30, 255))
    SIL = (206, 204, 214, 255)

    def sil(im):
        o = Image.new('RGBA', (18, 18), SIL)
        for yy in range(16):
            for xx in range(16):
                if im.getpixel((xx, yy))[3]:
                    o.putpixel((xx + 1, yy + 1), (0, 0, 0, 255))
        return o

    y = 3
    font.draw(sheet, 4, y, 'Vanilla spawn eggs (top) / their masks / Noctis eggs: monsters, bosses, folk, each with its mask under it', '#d3c1bf', False)
    y += 12
    for n, v in enumerate(van):
        bg = Image.new('RGBA', (18, 18), (14, 9, 20, 255)); bg.alpha_composite(v, (1, 1))
        sheet.alpha_composite(bg, (4 + n * cw + 24, y))
        sheet.alpha_composite(sil(v), (4 + n * cw + 24, y + 19))
    y += 42
    for n, e in enumerate(eggs):
        cx, cy = 4 + (n % cols) * cw, y + (n // cols) * 56
        bg = Image.new('RGBA', (18, 18), (14, 9, 20, 255)); bg.alpha_composite(e['img'], (1, 1))
        sheet.alpha_composite(bg, (cx + 24, cy))
        sheet.alpha_composite(sil(e['img']), (cx + 24, cy + 19))
        label = e['name'].replace(' Spawn Egg', '').replace(' Folk', '')
        font.draw(sheet, cx + 1, cy + 39, font.fit(label, cw - 2), '#a89aa4', False)
    out = ROOT / 'docs/gallery/eggs-0.3.png'
    sheet.resize((sheet.width * 6, sheet.height * 6), Image.NEAREST).save(out)


print(len(eggs), 'eggs')
if jar_ok := True:
    try:
        gallery()
    except Exception as exc:  # the gallery needs the patched jar and the Font; the icons themselves never do
        print('gallery skipped:', exc)
