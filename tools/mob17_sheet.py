"""Mobs 17 review sheets: before | after of rigs, 3/4 view at two scales, and the flat atlas.

    python tools/mob17_sheet.py OUT.png name [name ...] --after DIR [--before DIR] [--S 9] [--rows N]

before = textures of the repository (or --before DIR/assets/textures/entity), after = DIR/assets/textures/entity (tools/mob17_build.py --out DIR).
"""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bosses as B
from PIL import Image, ImageDraw


def tex_of(root, name):
    p = Path(root) / 'textures/entity' / (name + '.png')
    g = Path(root) / 'textures/entity' / (name + '_glow.png')
    return Image.open(p).convert('RGBA'), (Image.open(g).convert('RGBA') if g.exists() else None)


def main(argv):
    out = Path(argv[0])
    after = Path(argv[argv.index('--after') + 1]) / 'assets'
    before = Path(argv[argv.index('--before') + 1]) / 'assets' if '--before' in argv else B.ASSETS
    S = int(argv[argv.index('--S') + 1]) if '--S' in argv else 9
    rest, skip = [], False
    for a in argv[1:]:
        if skip: skip = False; continue
        if a in ('--after', '--before', '--S'): skip = True; continue
        if a == '--close': skip = False; continue
        if a.replace('.', '').isdigit() and '--close' in argv and argv.index('--close') + 1 == argv.index(a, 1): continue
        rest.append(a)
    names = rest
    rows = []
    close = '--close' in argv
    for n in names:
        rig = json.loads((before / 'rigs' / (n + '.json')).read_text()) if (before / 'rigs' / (n + '.json')).exists() else B.load(n)[0]
        rig_after = json.loads((after / 'rigs' / (n + '.json')).read_text()) if (after / 'rigs' / (n + '.json')).exists() else rig
        tiles = []
        if close:
            fr = float(argv[argv.index('--close') + 1]) if len(argv) > argv.index('--close') + 1 and argv[argv.index('--close') + 1].replace('.', '').isdigit() else .5
            for lab, root in (('before', before), ('after', after)):
                tex, glow = tex_of(root, n)
                im = B.render(rig if lab == 'before' else rig_after, tex, B.pose(rig, None, 0, .3), float(__import__('os').environ.get('MOB17_YAW', -22)), 8, 16, glow=glow, night=1.0, canvas=(60, 60))
                bb = im.getchannel('A').getbbox()
                im = im.crop((bb[0] - 8, bb[1] - 8, bb[2] + 8, bb[1] + int((bb[3] - bb[1]) * fr)))
                bg = Image.new('RGBA', im.size, (30, 24, 38, 255)); bg.alpha_composite(im)
                tiles.append(B.tile(bg, f'{n} {lab}', 1))
            rows.append(B.sheet(tiles, len(tiles), 4))
            continue
        for lab, root in (('before', before), ('after', after)):
            tex, glow = tex_of(root, n)
            for yaw, pitch in ((-32, 12), (150, 12)):
                tiles.append(B.tile(B.render(rig if lab == 'before' else rig_after, tex, B.pose(rig, None, 0, .3), yaw, pitch, S, glow=glow, night=1.0), f'{n} {lab}', S))
        rows.append(B.sheet(tiles, len(tiles), 4))
    W = max(r.width for r in rows)
    img = Image.new('RGB', (W, sum(r.height for r in rows)), (16, 12, 20))
    y = 0
    for r in rows:
        img.paste(r.convert('RGB'), (0, y)); y += r.height
    if img.width > 1400: img = img.resize((1400, round(img.height * 1400 / img.width)), Image.LANCZOS)
    img.save(out)
    print(out, img.size)


if __name__ == '__main__':
    main(sys.argv[1:])
