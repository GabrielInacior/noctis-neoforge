"""Armour of the plain gear layer (docs/GEAR.md "Armour art"): 15 sets, 60 inventory icons, 30 worn layers and the glow layers of the sets that shine.

    python tools/tex_armor_gear.py [--icons DIR] [--layers DIR]

Seven sets of ore metal (frostgold, silver, spirit iron, moonsteel, sunstone, vermilion, gehenite), three of gem (bloodstone, emerald, lapis) and five of
what monsters leave behind (wolfhide, batskin, wraithshroud, boneplate, chitin). This file keeps the ore list, the old palettes (tex_extras_gear.py still
reads them) and writes the files; the drawings live in the armour art kit:
  gear_armour_kit.py     palettes, the one shader (bevel, outline, emissive letters), the vanilla reader
  gear_armour_pat.py     surface patterns (lames, scales, lamellar, facets, plates, folds, carapace, fur, membrane)
  gear_armour_designs.py one ASCII design per set for every face of the 64x32 worn layers
  gear_armour_worn.py    the UV painter: faces to humanoid and humanoid_leggings layers plus the glow layers
  gear_armour_icons.py   half-map icons (3/4 view, one light from the top left, one pixel outline)
  gear_armour_sheet.py   flat review sheets (worn, icons) beside vanilla iron, diamond and netherite
Deterministic, no vanilla pixels, no randomness. Glow layers go to humanoid_glow/<set>.png and humanoid_leggings_glow/<set>.png and are drawn
bright by ArmourGlow.java.
"""
import argparse
import random
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gear_tiers as gt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ICONS = ROOT / 'src/main/resources/assets/noctis/textures/item'
LAYERS = ROOT / 'src/main/resources/assets/noctis/textures/entity/equipment'

ORE = ['frostgold', 'silver', 'spirit_iron', 'moonsteel', 'sunstone', 'vermilion', 'gehenite', 'bloodstone', 'emerald', 'lapis']
MOB = ['wolfhide', 'batskin', 'shroud', 'boneplate', 'chitin']


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


# ramp: a darkest .. d lightest; T light trim, t dark trim; X gem lit, x gem dark; K opening, k opening edge
PAL = {
    'frostgold': dict(a='#6e4614', b='#a8742a', c='#dca83e', d='#fbe08a', T='#e6f6ff', t='#6aa8e0', X='#bfe6ff', x='#4f88c0', out='#3a2408'),
    'silver': dict(a='#46546e', b='#7a8cae', c='#b4c6e0', d='#f4f8ff', T='#dfe8f2', t='#4e5e7e', X='#9fd0ff', x='#4a78b8', out='#1c2434'),
    'spirit_iron': dict(a='#2f6a5c', b='#4a9884', c='#7cd0b6', d='#c8f6e6', T='#f4fff9', t='#3a7c6c', X='#ffffff', x='#9ee8d2', out='#142e28'),
    'moonsteel': dict(a='#2f5296', b='#4a7fcb', c='#7ab4ea', d='#c4e4ff', T='#ffffff', t='#345aa0', X='#fff6c0', x='#e0b44a', out='#101c3c'),
    'sunstone': dict(a='#8c4a0c', b='#c77614', c='#f0a020', d='#ffd86a', T='#fff6c0', t='#e0602a', X='#ffffff', x='#ffe27a', out='#4a2406'),
    'vermilion': dict(a='#7c2422', b='#b03a2e', c='#e0563a', d='#fb9a60', T='#f0c450', t='#ba8228', X='#fff0a8', x='#d09030', out='#320e0e'),
    'gehenite': dict(a='#2c1a47', b='#4a2f7a', c='#6c459f', d='#9a6ad0', T='#ff9640', t='#c8462a', X='#ffd678', x='#ff9640', out='#0e0618'),
    'bloodstone': dict(a='#3c0c14', b='#7a1a26', c='#b83040', d='#f07a82', T='#e8c8c0', t='#4a1018', X='#ff8a96', x='#c0243a', out='#1a0408'),
    'emerald': dict(a='#0e5a2a', b='#1c9a48', c='#44d870', d='#b8ffd0', T='#f0fff4', t='#0e6a34', X='#ffffff', x='#8affb0', out='#05301a'),
    'lapis': dict(a='#14307a', b='#2a52c0', c='#4f7de6', d='#9ab8ff', T='#f0d060', t='#a8801c', X='#ffe27a', x='#c8a030', out='#0a1640'),
    'wolfhide': dict(a='#4a3426', b='#76563c', c='#a07a56', d='#d2b48c', T='#eadfc8', t='#8c8472', X='#e8c040', x='#a07820', out='#241810'),
    'batskin': dict(a='#2c1628', b='#4e2c46', c='#7a4668', d='#a8709a', T='#c8a0c0', t='#6a3a5e', X='#ff5a6a', x='#a01e3a', out='#140a14'),
    'shroud': dict(a='#3e4e66', b='#5e7490', c='#8aa0bc', d='#c8d8ea', T='#eaf8ff', t='#6a809c', X='#aaf4ff', x='#4ab0c8', out='#161e2c'),
    'boneplate': dict(a='#7c6e56', b='#a89a78', c='#cfc3a0', d='#f2ead2', T='#5a4d3a', t='#3a3226', X='#e8c040', x='#a07820', out='#2c261c'),
    'chitin': dict(a='#34121a', b='#5a2430', c='#8e3a48', d='#cc6672', T='#e8a050', t='#a05a28', X='#ffe070', x='#e08a20', out='#14080c'),
}


def build(glow=False):
    """({set_part: icon}, {set: (humanoid, leggings)}); with glow=True the layers are (humanoid, leggings, glow_humanoid, glow_leggings)."""
    import gear_armour_worn as W
    import gear_armour_icons as I
    icons = {}
    layers = {}
    for n in ORE + MOB:
        for part, im in I.icons_of(n).items():
            icons[f'{n}_{part}'] = im
        hu, lg, gh, gl = W.layers_of(n)
        layers[n] = (hu, lg, gh, gl) if glow else (hu, lg)
    return icons, layers


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--icons')
    ap.add_argument('--layers')
    a = ap.parse_args()
    icons, layers = build(glow=True)
    io = Path(a.icons) if a.icons else ICONS
    lo = Path(a.layers) if a.layers else LAYERS
    io.mkdir(parents=True, exist_ok=True)
    (lo / 'humanoid').mkdir(parents=True, exist_ok=True)
    (lo / 'humanoid_leggings').mkdir(parents=True, exist_ok=True)
    for k, im in icons.items():
        im.save(io / (k + '.png'))
    for sub in ('humanoid_glow', 'humanoid_leggings_glow'):
        (lo / sub).mkdir(parents=True, exist_ok=True)
    glows = 0
    for n, (h, l, gh, gl) in layers.items():
        h.save(lo / 'humanoid' / (n + '.png'))
        l.save(lo / 'humanoid_leggings' / (n + '.png'))
        for sub, im in (('humanoid_glow', gh), ('humanoid_leggings_glow', gl)):
            f = lo / sub / (n + '.png')
            if im is not None and im.getbbox():
                im.save(f)
                glows += 1
            elif f.exists():
                f.unlink()
    print('wrote', len(icons), 'icons,', 2 * len(layers), 'layers and', glows, 'glow layers')
