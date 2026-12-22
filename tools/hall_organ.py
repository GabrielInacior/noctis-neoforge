"""The pipes of the Hall organ: two blocks (the body of a pipe and its speaking mouth), their models and textures. Deterministic."""
import json
from pathlib import Path

from PIL import Image

A = Path(__file__).resolve().parents[1] / 'src/main/resources/assets/noctis'
TONES = [58, 82, 112, 150, 196, 232, 250, 214, 178, 150, 128, 108, 92, 76, 62, 50]   # light falls on a tin cylinder from the left


def pipe(mouth):
    im = Image.new('RGBA', (16, 16))
    for x in range(16):
        for y in range(16):
            v = TONES[x] + (-6 if (x * 7 + y * 3) % 11 == 0 else 0) + (5 if (x * 5 + y * 11) % 13 == 0 else 0)
            im.putpixel((x, y), (max(0, v - 8), max(0, v - 3), min(255, v + 6), 255))
    if mouth:
        for x in range(3, 13):
            top = 5 + abs(x * 2 - 15) // 4                                   # a pointed lip over a dark slot
            for y in range(top, 11):
                im.putpixel((x, y), (18, 14, 20, 255))
            im.putpixel((x, top - 1), (236, 196, 92, 255))
            im.putpixel((x, 11), (212, 164, 64, 255))
            im.putpixel((x, 12), (128, 92, 36, 255))
    return im


def put(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8', newline='\n')


def box(a, b):
    faces = {f: {'texture': '#all'} for f in ('north', 'south', 'east', 'west', 'up', 'down')}
    for f in ('up', 'down'):
        faces[f]['cullface'] = f
    return {'from': a, 'to': b, 'faces': faces}


def main():
    for name, mouth in (('hall_organ_pipe', False), ('hall_organ_mouth', True)):
        pipe(mouth).save(A / f'textures/block/{name}.png')
        put(A / f'models/block/{name}.json', {'parent': 'minecraft:block/block', 'textures': {'all': f'noctis:block/{name}', 'particle': f'noctis:block/{name}'},
                                               'elements': [box([2, 0, 5], [14, 16, 11]), box([5, 0, 2], [11, 16, 14]), box([3, 0, 3], [13, 16, 13])]})
        put(A / f'blockstates/{name}.json', {'variants': {'': {'model': f'noctis:block/{name}'}}})


if __name__ == '__main__':
    main()
