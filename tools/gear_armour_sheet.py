"""Review sheets of the armour beauty pass: worn sets from the three sides next to vanilla, and the 60 icons next to vanilla (docs/gallery/armour-art-*.png).

    python tools/gear_armour_sheet.py worn  OUT.png [--set frostgold,silver ...] [--group ore|gem|mob|all] [--scale 5] [--night]
    python tools/gear_armour_sheet.py icons OUT.png [--group ...] [--scale 8]
    python tools/gear_armour_sheet.py flat  OUT.png --set NAME [--scale 8]        the two 64x32 layers of one set, and its glow twins
    python tools/gear_armour_sheet.py compare OUT.png [--group ...] [--base REV]   before (REV, default the commit the pass started from) and after

The worn figures are a flat unfolding of the UV faces onto a mannequin (the real model has the same faces; the game adds its own light), a fast proxy
for the in-game captures made by the preview scene `armourart`. Vanilla layers and icons are read from the client jar, never copied into the repo.
"""
import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gear_armour_kit as K  # noqa: E402
import gear_armour_worn as W  # noqa: E402

BG = (58, 58, 70, 255)
SKIN, SHIRT, PANTS = (198, 156, 122, 255), (70, 80, 110, 255), (52, 52, 72, 255)
GROUPS = {
    'ore': ['frostgold', 'silver', 'spirit_iron', 'moonsteel', 'sunstone', 'vermilion', 'gehenite'],
    'gem': ['lapis', 'emerald', 'bloodstone'],
    'mob': ['wolfhide', 'batskin', 'shroud', 'boneplate', 'chitin'],
}
GROUPS['all'] = GROUPS['ore'] + GROUPS['gem'] + GROUPS['mob']
PARTS = ('helmet', 'chestplate', 'leggings', 'boots')


def crop(im, x, y, w, h, flip=False):
    c = im.crop((x, y, x + w, y + h))
    return c.transpose(Image.FLIP_LEFT_RIGHT) if flip else c


def figure(hu, lg, view, mannequin=True):
    """Flat figure of a layer pair. view: front, back, side. Returns an RGBA image."""
    box_ = W.box
    head, hat, body, arm, leg = W.HEAD, W.HAT, W.BODY, W.ARM, W.LEG
    if view == 'side':
        im = Image.new('RGBA', (10, 32), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        if mannequin:
            d.rectangle((1, 0, 8, 7), fill=SKIN)
            d.rectangle((3, 8, 6, 19), fill=SHIRT)
            d.rectangle((3, 20, 6, 31), fill=PANTS)

        def p(src, face, at):
            x, y, w, h = face
            im.alpha_composite(crop(src, x, y, w, h), at)
        p(lg, leg['right'], (3, 20))
        p(lg, body['right'], (3, 8))
        p(hu, leg['right'], (3, 20))
        p(hu, body['right'], (3, 8))
        p(hu, arm['right'], (3, 8))
        p(hu, head['right'], (1, 0))
        p(hu, hat['right'], (1, 0))
        return im
    im = Image.new('RGBA', (16, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if mannequin:
        d.rectangle((4, 0, 11, 7), fill=SKIN)
        d.rectangle((0, 8, 3, 19), fill=SKIN)
        d.rectangle((12, 8, 15, 19), fill=SKIN)
        d.rectangle((4, 8, 11, 19), fill=SHIRT)
        d.rectangle((4, 20, 11, 31), fill=PANTS)
    f = 'front' if view == 'front' else 'back'
    # viewed from the front the character's right is on the viewer's left; from behind it is on the right
    rl, ll = ((0, 12) if view == 'front' else (12, 0))
    rleg, lleg = ((4, 8) if view == 'front' else (8, 4))

    def p(src, face, at, flip=False):
        x, y, w, h = face
        im.alpha_composite(crop(src, x, y, w, h, flip), at)
    for src in (lg, hu):
        p(src, leg[f], (rleg, 20))
        p(src, leg[f], (lleg, 20), True)
    p(lg, body[f], (4, 8))
    p(hu, body[f], (4, 8))
    p(hu, arm[f], (rl, 8))
    p(hu, arm[f], (ll, 8), True)
    p(hu, head[f], (4, 0))
    p(hu, hat[f], (4, 0))
    return im


def lit(im, night):
    if not night:
        return im
    px = im.load()
    out = im.copy()
    o = out.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            o[x, y] = (int(r * .3), int(g * .3), int(b * .4), a)
    return out


def worn_cell(hu, lg, gh, gl, night):
    """front, back, side figures side by side with the glow added over (night shows only light that the glow gives)."""
    parts = []
    for v in ('front', 'back', 'side'):
        if night:
            a = lit(figure(hu, lg, v), True)
            g = figure(gh, gl, v, False)
            # glow replaces what it covers at full brightness
            a.alpha_composite(g)
        else:
            a = figure(hu, lg, v)
            g = figure(gh, gl, v, False)
            a.alpha_composite(g)
        parts.append(a)
    w = sum(p.width for p in parts) + 4 * (len(parts) - 1)
    cell = Image.new('RGBA', (w, 32), (0, 0, 0, 0))
    x = 0
    for p in parts:
        cell.alpha_composite(p, (x, 0))
        x += p.width + 4
    return cell


def vanilla_worn(v, mat):
    hu, lg = v.layer(mat, 'humanoid'), v.layer(mat, 'humanoid_leggings')
    return hu, lg, Image.new('RGBA', (64, 32)), Image.new('RGBA', (64, 32))


def worn_sheet(names, path, scale=5, night=False):
    from gear_armour_designs import DESIGNS
    v = K.Vanilla()
    items = [(m, vanilla_worn(v, m)) for m in ('iron', 'diamond', 'netherite')]
    for n in names:
        items.append((n, W.paint(n, DESIGNS[n]())))
    per_row = 4
    cells = [(n, worn_cell(*t, night)) for n, t in items]
    cw = max(c.width for _, c in cells)
    pad = 10
    rows = (len(cells) + per_row - 1) // per_row
    sh = Image.new('RGBA', (per_row * (cw * scale + pad) + pad, rows * (32 * scale + 24 + pad) + pad), (14, 14, 20, 255) if night else BG)
    d = ImageDraw.Draw(sh)
    font = ImageFont.load_default()
    for i, (n, c) in enumerate(cells):
        x = pad + (i % per_row) * (cw * scale + pad)
        y = pad + (i // per_row) * (32 * scale + 24 + pad)
        sh.alpha_composite(c.resize((c.width * scale, c.height * scale), Image.NEAREST), (x, y + 14))
        d.text((x, y), n, fill=(235, 235, 245, 255), font=font)
    sh.convert('RGB').save(path)


def flat_sheet(name, path, scale=8):
    from gear_armour_designs import DESIGNS
    hu, lg, gh, gl = W.paint(name, DESIGNS[name]())
    sh = Image.new('RGBA', (64 * scale * 2 + 30, 32 * scale * 2 + 30), BG)
    for i, im in enumerate((hu, lg, gh, gl)):
        bg = Image.new('RGBA', (64, 32), (90, 90, 104, 255))
        bg.alpha_composite(im)
        sh.alpha_composite(bg.resize((64 * scale, 32 * scale), Image.NEAREST), (10 + (i % 2) * (64 * scale + 10), 10 + (i // 2) * (32 * scale + 10)))
    sh.convert('RGB').save(path)


def icon_sheet(names, path, scale=8):
    from gear_armour_icons import icons_of
    v = K.Vanilla()
    font = ImageFont.load_default()
    rows = [('vanilla iron', [v.item(f'iron_{p}') for p in PARTS]), ('diamond', [v.item(f'diamond_{p}') for p in PARTS]),
            ('netherite', [v.item(f'netherite_{p}') for p in PARTS])]
    for n in names:
        im = icons_of(n)
        rows.append((n, [im[p] for p in PARTS]))
    cell = 16 * scale + 6
    label = 96
    sh = Image.new('RGBA', (label + 4 * cell + 4 * 20 + 20, len(rows) * (cell + 4) + 8), BG)
    d = ImageDraw.Draw(sh)
    for r, (lab, ims) in enumerate(rows):
        y = 4 + r * (cell + 4)
        d.text((6, y + cell // 2 - 4), lab, fill=(230, 230, 240, 255), font=font)
        for c, im in enumerate(ims):
            sh.alpha_composite(im.resize((16 * scale, 16 * scale), Image.NEAREST), (label + c * cell, y))
            sh.alpha_composite(im, (label + 4 * cell + 8 + c * 20, y + 4))
    sh.convert('RGB').save(path)


BASE_REV = 'd9a1fa4c'
ICON_DIR = 'src/main/resources/assets/noctis/textures/item/'
LAYER_DIR = 'src/main/resources/assets/noctis/textures/entity/equipment/'


def from_git(rev, path):
    import io
    import subprocess
    root = Path(__file__).resolve().parents[1]
    data = subprocess.run(['git', 'show', f'{rev}:{path}'], cwd=root, capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(data)).convert('RGBA')


def compare_sheet(names, path, rev=BASE_REV, scale=6):
    """One row per set: the four icons and the worn figure (front, back, side) before the pass, then the same after it."""
    from gear_armour_designs import DESIGNS
    from gear_armour_icons import icons_of
    font = ImageFont.load_default()
    rows = []
    for n in names:
        old_i = [from_git(rev, f'{ICON_DIR}{n}_{p}.png') for p in PARTS]
        old_w = worn_cell(from_git(rev, f'{LAYER_DIR}humanoid/{n}.png'), from_git(rev, f'{LAYER_DIR}humanoid_leggings/{n}.png'),
                          Image.new('RGBA', (64, 32)), Image.new('RGBA', (64, 32)), False)
        im = icons_of(n)
        new_i = [im[p] for p in PARTS]
        new_w = worn_cell(*W.paint(n, DESIGNS[n]()), False)
        rows.append((n, old_i, old_w, new_i, new_w))
    ic = 16 * 4
    cw = rows[0][2].width * scale
    ch = rows[0][2].height * scale
    half = 4 * ic + 20 + cw
    sh = Image.new('RGBA', (80 + 2 * half + 30, len(rows) * (ch + 22) + 30), BG)
    d = ImageDraw.Draw(sh)
    d.text((80, 6), 'before', fill=(255, 220, 160, 255), font=font)
    d.text((80 + half + 20, 6), 'after', fill=(160, 255, 200, 255), font=font)
    for r, (n, oi, ow, ni, nw) in enumerate(rows):
        y = 24 + r * (ch + 22)
        d.text((6, y + ch // 2), n, fill=(235, 235, 245, 255), font=font)
        for k, (icons, wc) in enumerate(((oi, ow), (ni, nw))):
            x0 = 80 + k * (half + 20)
            for c, im_ in enumerate(icons):
                sh.alpha_composite(im_.resize((ic, ic), Image.NEAREST), (x0 + c * ic, y + ch // 2 - ic // 2))
            sh.alpha_composite(wc.resize((cw, ch), Image.NEAREST), (x0 + 4 * ic + 20, y))
    sh.convert('RGB').save(path)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('what', choices=['worn', 'icons', 'flat', 'compare'])
    ap.add_argument('out')
    ap.add_argument('--set', default='')
    ap.add_argument('--group', default='all')
    ap.add_argument('--scale', type=int, default=0)
    ap.add_argument('--night', action='store_true')
    a = ap.parse_args()
    names = a.set.split(',') if a.set else GROUPS[a.group]
    if a.what == 'worn':
        worn_sheet(names, a.out, a.scale or 5, a.night)
    elif a.what == 'compare':
        compare_sheet(names, a.out, scale=a.scale or 5)
    elif a.what == 'icons':
        icon_sheet(names, a.out, a.scale or 8)
    else:
        flat_sheet(names[0], a.out, a.scale or 8)
