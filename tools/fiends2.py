"""Build the second creature roster: three or more natives for every Gehena region and variants of the Overworld families.

    python tools/fiends2.py              build + export every rig, lang names, spawn egg art
    python tools/fiends2.py --gallery    also draw docs/gallery/fiends-0.3.png (every kind) and fiends-gehena-biomes-0.3.png

The rigs live in tools/fiends2_<group>.py (one module per art family, shared helpers in fiends2_common.py). This file only
collects them; tools/bosses.py is imported for its renderer and is not modified. Ids, names and colours are read from
src/main/java/br/noctis/Fiends.java so the lang file and the spawn eggs always match the registry.
"""
import io, json, re, sys, zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiends2_common as C
import bosses as B
from PIL import Image
import fiends2_thorns, fiends2_flesh, fiends2_spires, fiends2_cold, fiends2_kin, fiends2_undead, fiends2_hunters, fiends2_limiar

ROOT = C.ROOT
A = ROOT / 'src/main/resources/assets/noctis'
GROUPS = [fiends2_thorns, fiends2_flesh, fiends2_spires, fiends2_cold, fiends2_kin, fiends2_undead, fiends2_hunters, fiends2_limiar]
KINDS = re.findall(r'new Kind\("([a-z_]+)", "([^"]+)", "([^"]*)", [^,]+, [^,]+, [^,]+, [^,]+, (?:true|false), 0x([0-9a-fA-F]+)',
                   (ROOT / 'src/main/java/br/noctis/Fiends.java').read_text(encoding='utf-8'))
NEW = [f.__name__ for g in GROUPS for f in g.RIGS]


def lang():
    """Entity and spawn egg names for every new kind: read-modify-write, keys only added."""
    names = {k[0]: k[1] for k in KINDS}
    for lg in ('en_us', 'pt_br'):
        p = A / 'lang' / (lg + '.json')
        d = json.loads(p.read_text(encoding='utf-8'))
        added = {}
        for i in NEW:
            added.setdefault('entity.noctis.' + i, names[i])
            if lg == 'en_us': added.setdefault('item.noctis.' + i + '_spawn_egg', names[i] + ' Spawn Egg')
        fresh = {k: v for k, v in added.items() if k not in d}
        if fresh:
            d.update(fresh)
            p.write_text(json.dumps(d, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        print(lg, 'lang keys added:', len(fresh))


def eggs():
    """Spawn egg art for the new kinds only, by the recipe of tools/eggs.py (vanilla's egg shape, shell in the creature colour)."""
    jar = next((ROOT / 'build/moddev/artifacts').glob('minecraft-patched-*-merged.jar'), None)
    if jar is None:
        print('no merged client jar in build/moddev/artifacts: spawn egg art skipped (run tools/eggs.py once the jar exists)')
        return
    shape = Image.open(io.BytesIO(zipfile.ZipFile(jar).read('assets/minecraft/textures/item/zombie_spawn_egg.png'))).convert('RGBA')
    px = shape.load()
    lum = {(x, y): (.2126 * px[x, y][0] + .7152 * px[x, y][1] + .0722 * px[x, y][2]) / 255 for y in range(16) for x in range(16) if px[x, y][3]}

    def shade(c, k): return tuple(max(0, min(255, round(v * k))) for v in c)
    colours = {k[0]: int(k[3], 16) for k in KINDS}
    for i in NEW:
        c = colours[i]
        shell = (c >> 16 & 255, c >> 8 & 255, c & 255)
        spots = shade(shell, .4)
        im = Image.new('RGBA', (16, 16))
        out = im.load()
        for (x, y), l in lum.items():
            a = px[x, y][3]
            spot = l >= .12 and ((x * 5 + y * 3) % 9 in (0, 1)) and ((x + 2 * y) % 4 != 3) and 3 <= x <= 12 and 3 <= y <= 13
            base, k = (spots, .6 + .7 * l) if spot else (shell, .45 + .9 * l)
            if l < .12: base, k = shade(shell, .25), 1
            out[x, y] = shade(base, k) + (a,)
        item = i + '_spawn_egg'
        im.save(A / f'textures/item/{item}.png')
        (A / f'models/item/{item}.json').write_text(json.dumps({'parent': 'minecraft:item/generated', 'textures': {'layer0': 'noctis:item/' + item}}), encoding='utf-8')
        (A / f'items/{item}.json').write_text(json.dumps({'model': {'type': 'minecraft:model', 'model': 'noctis:item/' + item}}), encoding='utf-8')
    print(len(NEW), 'spawn eggs')


def gallery():
    ids = ['fiend_' + k[0] for k in KINDS]
    names = [k[1] for k in KINDS]
    B.lineup(ids, names, 5, ROOT / 'docs/gallery/fiends-0.3.png', 9)
    # One row per Gehena region: its natives in spawn order.
    tiles = []
    biomes = ['thornlands', 'weeping_grove', 'sanguine_sea', 'ivory_wastes', 'mirror_lakes', 'ember_fen', 'obsidian_spires', 'glacier_of_sorrow',
              'frozen_catacombs', 'salt_of_ashes', 'penitent_dunes', 'charnel_fields', 'flesh_maw', 'vein_caverns', 'hollow_deeps']
    label = {k[0]: k[1] for k in KINDS}
    rows = []
    for b in biomes:
        j = json.loads((ROOT / f'src/main/resources/data/noctis/worldgen/biome/{b}.json').read_text(encoding='utf-8'))
        natives = [m['type'][7:] for m in j['spawners']['monster'] if m['type'].startswith('noctis:')]
        row = [C._tile('fiend_' + n, 4, label[n]) for n in natives]
        rows.append(B.sheet([_banner(b.replace('_', ' ').title(), 4 * 28)] + row, len(row) + 1, 4, (24, 18, 30, 255)))
    B.sheet(rows, 1, 4).convert('RGB').save(ROOT / 'docs/gallery/fiends-gehena-biomes-0.3.png')
    for f in ('fiends-0.3.png', 'fiends-gehena-biomes-0.3.png'):
        im = Image.open(ROOT / 'docs/gallery' / f)
        print(f, im.size)
        assert max(im.size) <= 8000, f


def _banner(text, h):
    from PIL import ImageDraw, ImageFont
    im = Image.new('RGBA', (170, h), (34, 26, 44, 255))
    ImageDraw.Draw(im).text((8, h // 2 - 8), text, fill=(236, 220, 190, 255), font=ImageFont.load_default(size=16))
    return im


if __name__ == '__main__':
    if '--only-limiar' in sys.argv:   # the Limiar's five creatures only: python tools/fiends2.py --only-limiar [--gallery]
        GROUPS = [fiends2_limiar]
        NEW = [f.__name__ for f in fiends2_limiar.RIGS]
    C.build([f for g in GROUPS for f in g.RIGS])
    lang()
    eggs()
    if '--gallery' in sys.argv and '--only-limiar' not in sys.argv: gallery()
