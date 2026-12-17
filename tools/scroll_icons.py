"""Draws the four 16x16 icons of noctis:art_scroll (Lessons.java) and writes its item models.

One silhouette, an open scroll between two rollers, with what the art's pact would put on it:
  vampire  spiked ebony finials, a wax seal shaped like a drop of blood
  wolf     bone finials, three claw strokes for writing, a crescent moon
  hunter   brass cross finials, a round brass seal with a cross and two ribbon tails
  (plain)  turned wooden finials and no seal: a scroll whose art is unknown
The item definition picks one from custom_model_data string 0, which Lessons.scroll sets.

  python tools/scroll_icons.py                 write textures, models and the item definition
  python tools/scroll_icons.py --sheet out.png also render a review sheet (--vanilla client.jar adds vanilla sprites)
"""
from pathlib import Path
import io, json, sys, zipfile
from PIL import Image, ImageDraw

root = Path(__file__).resolve().parents[1]
assets = root / 'src/main/resources/assets/noctis'

PAPER = {'O': '4f3b20', 'D': '9c7f50', 'M': 'cdb384', 'L': 'e9d9ab', 'H': 'faf0cd'}

ICONS = {
    'plain': ({'F': '2e2010', 'f': '8a6432', 'g': 'bd9152', 'i': '8d7349'}, [
        '................',
        '.FF..........FF.',
        'FggFOOOOOOOOFggF',
        'FffFHHHHHHHHFffF',
        '.FFOLLLLLLLLOFF.',
        '...ODDDDDDDDO...',
        '...OLLLLLLLMO...',
        '...OLiiiiiLMO...',
        '...OLLLLLLLMO...',
        '...OLiiiiLLMO...',
        '...OLLLLLLLMO...',
        '.FFODDDDDDDDOFF.',
        'FggFHHHHHHHHFggF',
        'FffFMMMMMMMMFffF',
        '.FFOOOOOOOOOOFF.',
        '................',
    ]),
    'vampire': ({'F': '150a10', 'f': '43202d', 'g': '7a3d4b', 'i': '8e2430',
                 'S': '4d0610', 's': 'a5111f', 't': 'dd3038', 'w': 'ff9d92'}, [
        '.F............F.',
        'FgF..........FgF',
        'FggFOOOOOOOOFggF',
        'FffFHHHHHHHHFffF',
        '.FFOLLLLLLLLOFF.',
        '...ODDDDDDDDO...',
        '...OLiiiiSLMO...',
        '...OLLLLSsSMO...',
        '...OLiiSwtsSO...',
        '...OLLSwttsSO...',
        '...OLiSttssSO...',
        '.FFODDDSssSDOFF.',
        'FggFHHHHSSHHFggF',
        'FffFMMMMMMMMFffF',
        'FfFOOOOOOOOOOFfF',
        '.F............F.',
    ]),
    'wolf': ({'F': '3b3428', 'f': 'b9ad93', 'g': 'ece5d0', 'i': '6e4d31',
              'S': '1c3350', 's': '4f86b0', 't': '9ed3ea', 'w': 'effcff'}, [
        '.FF..........FF.',
        'FggF........FggF',
        '.FgFOOOOOOOOFgF.',
        'FggFHHHHHHHHFggF',
        '.FFOLLLLLLLLOFF.',
        '...ODDDDDDDDO...',
        '...OLLiLLiLMO...',
        '...OLiLLiLLiO...',
        '...OiLLiLLiMO...',
        '...OLLLLSSSMO...',
        '...OLLLSwtSSO...',
        '.FFODDStSDDDOFF.',
        'FggFHHStSHHHFggF',
        '.FfFMMSssSSMFfF.',
        'FffFOOOSSSOOFffF',
        '.FF..........FF.',
    ]),
    'hunter': ({'F': '4a2f08', 'f': 'b77f1c', 'g': 'f2cb5c', 'i': '5b6473',
                'S': '543406', 's': 'c38d1d', 't': 'f6d565', 'w': 'fff6bf',
                'R': '1d2c55', 'r': '3f5fa8'}, [
        '.F............F.',
        'FgF..........FgF',
        'gggFOOOOOOOOFggg',
        'FfFFHHHHHHHHFFfF',
        '.F.OLLLLLLLLO.F.',
        '...ODDDDDDDDO...',
        '...OLLLSSSLMO...',
        '...OLLSswsSMO...',
        '...OLSsswssSO...',
        '...OLSwwwwwSO...',
        '.F.OLSsswssSO.F.',
        'FgFODDSswsSDOFgF',
        'gggFHHRSSSrHFggg',
        'FfFFMMRrMRrMFFfF',
        '.F.OOORROORRO.F.',
        '......R...R.....',
    ]),
}


def draw(name):
    extra, rows = ICONS[name]
    pal = {**PAPER, **extra}
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), name
    im = Image.new('RGBA', (16, 16))
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c != '.':
                im.putpixel((x, y), tuple(bytes.fromhex(pal[c])) + (255,))
    return im


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf8')


def main():
    model = lambda name: {'type': 'minecraft:model', 'model': 'noctis:item/' + name}
    name_of = lambda k: 'art_scroll' if k == 'plain' else 'art_scroll_' + k
    for k in ICONS:
        draw(k).save(assets / 'textures/item' / (name_of(k) + '.png'))
        write_json(assets / 'models/item' / (name_of(k) + '.json'),
                   {'parent': 'minecraft:item/generated', 'textures': {'layer0': 'noctis:item/' + name_of(k)}})
    write_json(assets / 'items/art_scroll.json', {'model': {
        'type': 'minecraft:select', 'property': 'minecraft:custom_model_data', 'index': 0,
        'cases': [{'when': k, 'model': model(name_of(k))} for k in ('vampire', 'wolf', 'hunter')],
        'fallback': model('art_scroll')}})
    if '--sheet' in sys.argv:
        sprites = [(k, draw(k)) for k in ICONS]
        if '--vanilla' in sys.argv:
            with zipfile.ZipFile(sys.argv[sys.argv.index('--vanilla') + 1]) as jar:
                for v in ('paper', 'map', 'writable_book', 'enchanted_book', 'name_tag'):
                    sprites.append((v, Image.open(io.BytesIO(jar.read(f'assets/minecraft/textures/item/{v}.png'))).convert('RGBA')))
        cell, z = 150, 8
        sheet = Image.new('RGBA', (cell * len(sprites), 200), (139, 139, 139, 255))
        d = ImageDraw.Draw(sheet)
        for n, (label, im) in enumerate(sprites):
            big = im.resize((16 * z, 16 * z), Image.NEAREST)
            sheet.alpha_composite(big, (n * cell + 11, 4))
            sheet.alpha_composite(im, (n * cell + 67, 144))
            d.text((n * cell + 10, 172), label, fill=(255, 255, 255, 255))
        sheet.save(sys.argv[sys.argv.index('--sheet') + 1])


if __name__ == '__main__':
    main()
