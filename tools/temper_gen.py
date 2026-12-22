"""Temper Cores (docs/GEAR.md "Tempering"): icons, item models, recipes and names. Run after editing this file.

  python tools/temper_gen.py

The three icons are three different objects (a caged shard, a clawed ember, a ringed eye), not one shape recoloured.
"""
import json
from pathlib import Path

from PIL import Image

root = Path(__file__).resolve().parents[1]
res = root / 'src/main/resources'
assets = res / 'assets/noctis'

ART = {
    # a diamond shard of frost held in an iron cage
    'ascendant_temper_core': ({'k': '#1a1c2c', 'i': '#6b7089', 'I': '#aab0c6', 'b': '#3f86c4', 'B': '#86d0f0', 'w': '#eafcff'}, [
        '................',
        '.......kk.......',
        '......kIIk......',
        '.....kkwBkk.....',
        '....kik BBkik...',
        '...kIkwBBbkIk...',
        '..kIkwBBBbbkik..',
        '..kIkBBBbbbkik..',
        '...kikBBbbkik...',
        '....kikBbkik....',
        '.....kkbbkk.....',
        '......kiik......',
        '.....kIIiik.....',
        '....kiiiiiik....',
        '....kkkkkkkk....',
        '................']),
    # a burning heart gripped by three red claws
    'exalted_temper_core': ({'k': '#1d0d10', 'c': '#7a1f24', 'C': '#b8443a', 'o': '#e2761c', 'y': '#ffc445', 'w': '#fff0b0'}, [
        '................',
        '..kk........kk..',
        '..kCk..kk..kCk..',
        '...kCkkyykkCk...',
        '...kckoyyokck...',
        '..kkkoywwyokkk..',
        '..kcoowwwyoock..',
        '..kcooywwyoock..',
        '...kcooyyoock...',
        '....kcooooCk....',
        '.....kccCCk.....',
        '......kccCk.....',
        '.......kck......',
        '.......kCk......',
        '........k.......',
        '................']),
    # a slit violet eye inside a broken ring of dark stone
    'eternal_temper_core': ({'k': '#0c0912', 's': '#35293f', 'S': '#5d4a6c', 'v': '#7b2fb4', 'V': '#c372f0', 'w': '#f6dcff', 'g': '#43d6a4'}, [
        '................',
        '.....kkkkkk.....',
        '...kkSSSSSSkk...',
        '..kSSkkkkkkssk..',
        '..kSk..vv..ksk..',
        '.kSk.vvVVvv.ksk.',
        '.kSkvVVkwVVvksk.',
        '.ggkvVVkkVVvkgg.',
        '.kSkvVVkkVVvksk.',
        '.kSk.vvVVvv.ksk.',
        '..kSk..vv..ksk..',
        '..kSskkkkkksSk..',
        '...kksssssskk...',
        '.....kkggkk.....',
        '.......kk.......',
        '................']),
}

RECIPES = {
    'ascendant_temper_core': (['FSF', 'STS', 'FSF'], {'T': 'noctis:ascendant_upgrade_template', 'F': 'noctis:frostgold_ingot', 'S': 'noctis:spirit_iron_ingot'}),
    'exalted_temper_core': ([' V ', 'HTH', ' V '], {'T': 'noctis:exalted_upgrade_template', 'V': 'noctis:vermilion_ingot', 'H': 'noctis:cinder_heart'}),
    'eternal_temper_core': (['GEG', 'ETE', 'GEG'], {'T': 'noctis:eternal_upgrade_template', 'G': 'noctis:gehenite_ingot', 'E': 'noctis:void_eye'}),
}

NAMES = {
    'ascendant_temper_core': ('Ascendant Temper Core', 'Núcleo de Têmpera Ascendente'),
    'exalted_temper_core': ('Exalted Temper Core', 'Núcleo de Têmpera Exaltado'),
    'eternal_temper_core': ('Eternal Temper Core', 'Núcleo de Têmpera Eterno'),
}


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf8', newline='\n')


def main():
    for name, (pal, rows) in ART.items():
        assert len(rows) == 16 and all(len(r) == 16 for r in rows), (name, [len(r) for r in rows])
        im = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch in pal:
                    h = pal[ch]
                    im.putpixel((x, y), (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16), 255))
        im.save(assets / 'textures/item' / (name + '.png'))
        write(assets / 'items' / (name + '.json'), {'model': {'type': 'minecraft:model', 'model': 'noctis:item/' + name}})
        write(assets / 'models/item' / (name + '.json'), {'parent': 'minecraft:item/generated', 'textures': {'layer0': 'noctis:item/' + name}})
    for name, (pattern, key) in RECIPES.items():
        write(res / 'data/noctis/recipe' / (name + '.json'), {'type': 'minecraft:crafting_shaped', 'category': 'equipment', 'key': key, 'pattern': pattern,
                                                            'result': {'id': 'noctis:' + name}})
    for lang, i in (('en_us', 0), ('pt_br', 1)):
        path = assets / 'lang' / (lang + '.json')
        raw = path.read_bytes()
        data = json.loads(raw.decode('utf8'))
        for name, pair in NAMES.items():
            data['item.noctis.' + name] = pair[i]
        text = json.dumps(data, ensure_ascii=False, indent=2) + '\n'
        if b'\r\n' in raw:
            text = text.replace('\n', '\r\n')
        path.write_bytes(text.encode('utf8'))
    print('temper_gen: %d cores' % len(ART))


if __name__ == '__main__':
    main()
