"""Spawn eggs in vanilla's own template: the egg silhouette of every vanilla egg, a 1px outline in a darker tone of
the shell (not black), light from the upper left, and a second colour laid out in one of six spot patterns.  The two
colours are the creature's two dominant tones, read from its entity texture; bosses carry a glint and a lit crown,
elders a glint.  tools/gallery sheet: docs/gallery/eggs-0.3.png (vanilla row on top, silhouette row below)."""
import json, re, zlib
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

# vanilla's egg: rows 1..14, 4 px wide at the top widening to 12 and closing again
SPAN = {1: (6, 9), 2: (5, 10), 3: (4, 11), 4: (3, 12), 5: (3, 12), 6: (2, 13), 7: (2, 13), 8: (2, 13), 9: (2, 13), 10: (2, 13),
        11: (2, 13), 12: (3, 12), 13: (4, 11), 14: (5, 10)}
MASK = {(x, y) for y, (a, b) in SPAN.items() for x in range(a, b + 1)}
RIM = {(x, y) for x, y in MASK if any((x + i, y + j) not in MASK for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))}
# spot vocabularies: s spot, t its shadow, l its light, e dark eye, w white glint
PATTERNS = {
    'blotch': """
................
................
................
................
.......ss.......
....ss..ss..ss..
...sst.....sst..
.........s......
..s..ss.....s...
.sst.sst...sst..
.............t..
....ss..ss......
.....t...t......
................
................
................""",
    'band': """
................
................
................
................
................
................
................
................
................
..ss.ss.ss..ss..
.ssssssssssssss.
.ssttsssttssssss
..sssssssssssss.
...sttsssttss...
................
................""",
    'face': """
................
................
................
................
................
................
....ee....ee....
....ee....ee....
................
.....ssssss.....
.....stttts.....
................
................
................
................
................""",
    'stripes': """
................
................
................
................
.......s........
......ss..s.....
.....ss..ss.....
....ss..ss..s...
...ss..ss..ss...
..ss..ss..ss....
.ss..ss..ss.....
.....s..ss......
.........s......
................
................
................""",
    'speckle': """
................
................
................
................
...s....t...s...
.....s......t...
.s.......s......
.....t..s....s..
...s......t.....
.....s...s...s..
.t.....s........
....s.....t.....
......s..s......
................
................
................""",
    'crest': """
................
................
......s..s......
......ssss......
.....sssss......
......ss........
................
................
.....ee..ee.....
................
.....s....s.....
......ssss......
................
................
................
................""",
}
ELDER = ('elder', 'matriarch', 'packlord', 'lord', 'king', 'queen', 'warden', 'ancient', 'alpha', 'colossus', 'revenant')


def pick_pattern(e):
    if e['kind'] == 'boss':
        return 'crest'
    if e['kind'] == 'folk':
        return 'face'
    names = [n for n in PATTERNS if n not in ('crest', 'face')]
    return names[zlib.crc32(e['id'].encode()) % len(names)] if zlib.crc32(e['id'].encode()) % 5 else 'face'


def paint_egg(e):
    tones = dominant(e['tex']) if e['tex'] else None
    base = readable(tones[0] if tones else e['fallback'])
    if e['kind'] == 'folk':
        spot = (232, 214, 188)
    elif tones and tones[1]:
        spot = tones[1]
    else:
        l = lum(base)
        spot = mix(base, (255, 255, 255), .45) if l < 130 else shade(base, .55)
    if abs(lum(spot) - lum(base)) < 38:
        spot = mix(spot, (255, 255, 255), .4) if lum(base) < 140 else shade(spot, .6)
    spot = tuple(int(v) for v in spot)
    ramp = dict(o_hi=shade(base, .56), o_lo=shade(base, .42), d=shade(base, .74), m=base, l=mix(base, (255, 255, 255), .26),
                h=mix(base, (255, 255, 255), .52))
    im = Image.new('RGBA', (16, 16))
    out = im.load()
    pat = PATTERNS[pick_pattern(e)].strip('\n').split('\n')
    shell = {}
    for x, y in MASK:
        if (x, y) in RIM:
            out[x, y] = ramp['o_hi' if x + y < 16 else 'o_lo'] + (255,)
            continue
        s = x + y - 15
        tone = 'l' if s <= -4 else 'd' if s >= 5 else 'm'
        shell[x, y] = tone
        out[x, y] = ramp[tone] + (255,)
    for x, y in ((5, 3), (4, 4), (4, 5)):
        if (x, y) in shell:
            shell[x, y] = 'h'
            out[x, y] = ramp['h'] + (255,)
    f = dict(d=.78, m=1.0, l=1.14, h=1.3)
    for y, row in enumerate(pat):
        for x, ch in enumerate(row):
            if ch == '.' or (x, y) not in shell:
                continue
            k = f[shell[x, y]]
            if ch == 's':
                c = shade(spot, k) if k <= 1 else mix(spot, (255, 255, 255), k - 1)
            elif ch == 't':
                c = shade(spot, .7 * min(k, 1))
            elif ch == 'l':
                c = mix(spot, (255, 255, 255), .4)
            elif ch == 'e':
                c = (20, 14, 24) if e['kind'] != 'boss' else mix(spot, (255, 240, 200), .6)
            else:
                continue
            out[x, y] = tuple(int(v) for v in c) + (255,)
    elder = e['kind'] == 'boss' or any(w in e['id'] for w in ELDER)
    if elder:
        for x, y in ((5, 2), (4, 3)):
            out[x, y] = (255, 248, 220, 255)
        out[4, 2] = (255, 248, 220, 255)
    if e['kind'] == 'boss':
        for x in range(6, 10):
            out[x, 1] = mix(spot, (255, 232, 160), .5) + (255,)
        for x, y in ((5, 2), (10, 2)):
            out[x, y] = mix(spot, (255, 232, 160), .5) + (255,)
    return im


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
