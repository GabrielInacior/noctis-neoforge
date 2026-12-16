"""Worn accessory rigs: one small tinted model per category, drawn by Dressing.worn.

The texture is a neutral metal so the renderer can tint it with the piece's own colour. Boxes are
[u, v, x, y, z, w, h, d] in the part's space (body: x -4..4, y 0..12, z -2..2).
Run: python tools/accessory_rigs.py
"""
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
RIGS = ROOT / 'src/main/resources/assets/noctis/rigs'
TEX = ROOT / 'src/main/resources/assets/noctis/textures/entity'

# kind -> {bone: [boxes without uv]}
KINDS = {
    # chain across the collarbone and a drop gem on the breastbone
    'pendant': {'body': [(-2.6, 0.0, -2.45, 5.2, 0.4, 0.4), (-2.2, 0.4, -2.45, 0.4, 1.4, 0.4), (1.8, 0.4, -2.45, 0.4, 1.4, 0.4),
                         (-1.6, 1.8, -2.45, 3.2, 0.4, 0.4), (-1.0, 2.2, -2.6, 2.0, 2.4, 0.6), (-0.5, 2.7, -2.75, 1.0, 1.4, 0.3)]},
    # a broad belt with a square buckle
    'belt': {'body': [(-4.35, 9.2, -2.35, 8.7, 1.6, 0.35), (-4.35, 9.2, 2.0, 8.7, 1.6, 0.35), (-4.35, 9.2, -2.0, 0.35, 1.6, 4.0),
                      (4.0, 9.2, -2.0, 0.35, 1.6, 4.0), (-1.3, 8.9, -2.6, 2.6, 2.2, 0.35), (-0.6, 9.5, -2.8, 1.2, 1.0, 0.25)]},
    # a brooch on the left shoulder with a short pin
    'pin': {'body': [(1.6, 1.2, -2.5, 2.0, 2.0, 0.5), (2.1, 1.7, -2.7, 1.0, 1.0, 0.3), (1.8, 3.2, -2.45, 1.6, 0.4, 0.3)]},
    # a charm swinging from the belt, on the right hip
    'charm': {'body': [(-3.6, 9.6, -2.3, 0.35, 1.6, 0.35), (-4.0, 11.2, -2.45, 1.2, 1.5, 0.6), (-3.75, 11.5, -2.7, 0.7, 0.9, 0.3)]},
    # a ring on the right hand
    'ring': {'right_arm': [(-3.2, 9.0, -2.15, 4.3, 0.7, 0.3), (-3.2, 9.0, 1.85, 4.3, 0.7, 0.3), (-3.2, 9.0, -2.0, 0.3, 0.7, 4.0),
                           (0.8, 9.0, -2.0, 0.3, 0.7, 4.0), (-1.6, 8.7, -2.35, 1.0, 1.1, 0.3)]},
    # a reliquary on the back between the shoulder blades
    'relic': {'body': [(-2.0, 2.0, 2.15, 4.0, 5.0, 1.0), (-1.2, 3.0, 3.1, 2.4, 3.0, 0.4), (-0.4, 1.0, 2.4, 0.8, 1.0, 0.5)]},
}


def texture():
    im = Image.new('RGBA', (256, 256), (0, 0, 0, 0))
    px = im.load()
    for y in range(64):
        for x in range(128):
            edge = x % 8 in (0, 7) or y % 8 in (0, 7)
            base = 150 if edge else 215
            if (x + y) % 11 == 0:
                base = 245
            px[x, y] = (base, base, base, 255)
    return im


def main():
    RIGS.mkdir(parents=True, exist_ok=True)
    texture().save(TEX / 'acc_base.png')
    for kind, bones in KINDS.items():
        parts = [{'name': 'head', 'parent': 'root', 'pivot': [0, 0, 0], 'boxes': []}]
        for name in ('body', 'right_arm'):
            boxes = []
            for i, b in enumerate(bones.get(name, [])):
                boxes.append([(i * 18) % 120, 0] + [round(v, 3) for v in b])
            parts.append({'name': name, 'parent': 'root', 'pivot': [0, 0, 0], 'boxes': boxes})
        tracks = [{'bone': 'body', 'clip': c, 'duration': 1, 'keys': [[0, 0.0, 0.0, 0.0]]} for c in ('idle', 'walk', 'strike', 'awaken')]
        (RIGS / ('acc_' + kind + '.json')).write_text(json.dumps({'parts': parts, 'tracks': tracks}), encoding='utf8')
        (TEX / ('acc_' + kind + '.png')).write_bytes((TEX / 'acc_base.png').read_bytes())
    (TEX / 'acc_base.png').unlink()
    print('accessory rigs ok:', ', '.join(KINDS))


if __name__ == '__main__':
    main()
