"""Spawn egg art for every Noctis creature: vanilla's egg shape, its shading kept as a ramp, the
shell in the creature's colour and the spots in a contrasting one. Ids and colours are read from
the Java sources so the eggs always match Eggs.java."""
import io, json, re, zipfile
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / 'src/main/java/br/noctis'
A = ROOT / 'src/main/resources/assets/noctis'
z = zipfile.ZipFile(next((ROOT / 'build/moddev/artifacts').glob('minecraft-patched-*-merged.jar')))
shape = Image.open(io.BytesIO(z.read('assets/minecraft/textures/item/zombie_spawn_egg.png'))).convert('RGBA')


def hexrgb(v):
    return (v >> 16 & 255, v >> 8 & 255, v & 255)


def shade(c, k):
    return tuple(max(0, min(255, round(x * k))) for x in c)


eggs = []
fiends = re.findall(r'new Kind\("([a-z_]+)", "([^"]+)", "[^"]*", [^,]+, [^,]+, [^,]+, [^,]+, (?:true|false), 0x([0-9a-fA-F]+)', (JAVA / 'Fiends.java').read_text(encoding='utf-8'))
for fid, name, col in fiends:
    c = int(col, 16)
    eggs.append((fid + '_spawn_egg', name + ' Spawn Egg', hexrgb(c), shade(hexrgb(c), .4)))
bosses = re.findall(r'new Kind\("([^"]+)", "boss_[a-z]+", [^)]*?, 0x([0-9a-fA-F]+), BossEvent', (JAVA / 'Dread.java').read_text(encoding='utf-8'))
eggs_java = (JAVA / 'Eggs.java').read_text(encoding='utf-8')
boss_ids = re.findall(r'"([a-z_]+)"', re.search(r'bossIds = \{([^}]*)\}', eggs_java).group(1))
for (name, col), bid in zip(bosses, boss_ids):
    eggs.append((bid + '_spawn_egg', name.split(',')[0] + ' Spawn Egg', hexrgb(int(col, 16)), (26, 15, 28)))
factions = re.findall(r'new Faction\("([a-z]+)", "([^"]+)"', (JAVA / 'Denizens.java').read_text(encoding='utf-8'))
hues = [int(h, 16) for h in re.findall(r'0x([0-9a-fA-F]{6})', re.search(r'factionHue = \{([^}]*)\}', eggs_java).group(1))]
for i, (fid, name) in enumerate(factions):
    eggs.append((fid + '_folk_spawn_egg', name + ' Folk Spawn Egg', hexrgb(hues[i % len(hues)]), (232, 216, 192)))

# The vanilla egg: shell pixels and spot pixels, told apart by the zombie egg's two colours.
px = shape.load()
lum = {}
for y in range(16):
    for x in range(16):
        r, g, b, a = px[x, y]
        if a:
            lum[(x, y)] = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255
zombie_shell = (0, 175, 175)
lang_path = A / 'lang/en_us.json'
lang = json.loads(lang_path.read_text(encoding='utf-8'))
for item, name, shell, spots in eggs:
    im = Image.new('RGBA', (16, 16))
    out = im.load()
    for (x, y), l in lum.items():
        r, g, b, a = px[x, y]
        # Spots: small clusters scattered over the shell, away from the outline.
        is_spot = l >= 0.12 and ((x * 5 + y * 3) % 9 in (0, 1)) and ((x + 2 * y) % 4 != 3) and 3 <= x <= 12 and 3 <= y <= 13
        base = spots if is_spot else shell
        k = 0.45 + 0.9 * l if not is_spot else 0.6 + 0.7 * l
        if l < 0.12:
            base, k = shade(shell, .25), 1
        out[x, y] = shade(base, k) + (a,)
    im.save(A / f'textures/item/{item}.png')
    (A / f'models/item/{item}.json').write_text(json.dumps({'parent': 'minecraft:item/generated', 'textures': {'layer0': 'noctis:item/' + item}}), encoding='utf-8')
    (A / f'items/{item}.json').write_text(json.dumps({'model': {'type': 'minecraft:model', 'model': 'noctis:item/' + item}}), encoding='utf-8')
    lang['item.noctis.' + item] = name
lang['itemGroup.noctis.creatures'] = 'Noctis • Creatures'
lang_path.write_text(json.dumps(dict(sorted(lang.items())), indent=2, ensure_ascii=False), encoding='utf-8')
print(len(eggs), 'eggs')
