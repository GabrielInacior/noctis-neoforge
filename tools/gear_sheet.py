"""Review sheets of the gear layer: new sprites next to vanilla ones, at 8x and at 1x (docs/GEAR.md, docs/gallery).

    python tools/gear_sheet.py materials|tools|armour|mobs|layers|extras|round2 OUT.png [--jar CLIENT.jar] [--scale 8]

The vanilla sprites are read from the Minecraft client jar (default: the Gradle cache copy of 26.1.2), never copied into the repo.
"""
import argparse
import io
import sys
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
ITEM = ROOT / 'src/main/resources/assets/noctis/textures/item'
BLOCK = ROOT / 'src/main/resources/assets/noctis/textures/block'
EQ = ROOT / 'src/main/resources/assets/noctis/textures/entity/equipment'
DEFAULT_JAR = Path.home() / '.gradle/caches/neoformruntime/artifacts/minecraft_26.1.2_client.jar'
BG = (68, 68, 78, 255)


class Vanilla:
    def __init__(self, jar):
        self.z = zipfile.ZipFile(jar)

    def get(self, path):
        return Image.open(io.BytesIO(self.z.read('assets/minecraft/textures/' + path))).convert('RGBA')

    def item(self, name):
        return self.get(f'item/{name}.png')

    def block(self, name):
        return self.get(f'block/{name}.png')


def ours(kind, name):
    return Image.open({'item': ITEM, 'block': BLOCK}[kind] / f'{name}.png').convert('RGBA')


def sheet(title, rows, path, scale=8, one=True):
    """rows: [(label, [(caption, image)])]. Each image is drawn at `scale`, then the whole row again at 1x on the right."""
    font = ImageFont.load_default()
    label_w, pad = 150, 6
    cols = max(len(r[1]) for r in rows)
    size = max(max(im.size) for r in rows for _, im in r[1])
    cell = size * scale + pad
    one_w = (cols * (size + 4) + 8) if one else 0
    W = label_w + cols * cell + one_w
    H = 26 + len(rows) * (cell + 14)
    sh = Image.new('RGBA', (W, H), BG)
    d = ImageDraw.Draw(sh)
    d.text((6, 6), title, fill=(235, 235, 245, 255), font=font)
    for r, (label, items) in enumerate(rows):
        y = 26 + r * (cell + 14)
        d.text((6, y + cell // 2 - 4), label, fill=(220, 220, 230, 255), font=font)
        for c, (cap, im) in enumerate(items):
            x = label_w + c * cell
            big = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
            sh.alpha_composite(big, (x, y))
            d.text((x + 2, y + cell - 10), cap, fill=(190, 190, 205, 255), font=font)
            if one:
                sh.alpha_composite(im, (label_w + cols * cell + 8 + c * (size + 4), y + 4))
    sh.convert('RGB').save(path)


def sheet_materials(v):
    names = ['spirit_iron_ingot', 'frostgold_ingot', 'spirit_iron_nugget', 'frostgold_nugget', 'vermilion_nugget', 'gehenite_nugget', 'raw_spirit_iron', 'raw_frostgold']
    van = {'iron_ingot': 'iron', 'gold_ingot': 'gold', 'iron_nugget': 'iron n', 'gold_nugget': 'gold n', 'raw_iron': 'raw iron', 'raw_gold': 'raw gold', 'copper_ingot': 'copper'}
    rows = [('vanilla metals', [(c, v.item(k)) for k, c in van.items()]),
            ('existing noctis', [(k, ours('item', k)) for k in ('silver_ingot', 'vermilion_ingot', 'gehenite_ingot', 'moonsteel', 'silver_nugget', 'moonsteel_nugget', 'raw_silver', 'raw_moonsteel')]),
            ('new ingots', [(k, ours('item', k)) for k in names[:2]]),
            ('new nuggets, shard', [(k, ours('item', k)) for k in names[2:6]] + [('sunstone_shard', ours('item', 'sunstone_shard'))]),
            ('new raw', [(k, ours('item', k)) for k in names[6:]]),
            ('mob drops', [(k, ours('item', k)) for k in ('werewolf_hide', 'bat_membrane', 'wraith_shroud', 'ossified_plate', 'fiend_chitin')]),
            ('vanilla leather etc', [(k, v.item(k)) for k in ('leather', 'rabbit_hide', 'phantom_membrane', 'bone', 'turtle_scute', 'string')]),
            ('blocks', [('iron_block', v.block('iron_block')), ('gold_block', v.block('gold_block')), ('raw_iron_block', v.block('raw_iron_block')), ('raw_gold_block', v.block('raw_gold_block'))]
             + [(k, ours('block', k)) for k in ('spirit_iron_block', 'frostgold_block', 'raw_spirit_iron_block', 'raw_frostgold_block', 'sunstone_lamp', 'moonsteel_lamp')])]
    return rows


def sheet_extras(v):
    import gear
    return [('vanilla', [('shears', v.item('shears')), ('honey_bottle', v.item('honey_bottle')), ('potion', v.item('potion')), ('glass_bottle', v.item('glass_bottle')),
                         ('gunpowder', v.item('gunpowder')), ('sugar', v.item('sugar')), ('copper_ingot', v.item('copper_ingot')), ('brick', v.item('brick'))]),
            ('dust and alloys', [(k, ours('item', k)) for k in gear.PLAIN] + [(k, ours('item', k)) for k in [t['id'] for t in gear.SHEARS]]),
            ('tonics', [(k['id'], ours('item', k['id'])) for k in gear.TONICS]),
            ('vanilla blocks', [(k, v.block(k)) for k in ('iron_block', 'stone_bricks', 'polished_andesite', 'copper_grate', 'chiseled_stone_bricks', 'white_wool')]),
            ('metal blocks', [(c['id'], ours('block', c['id'])) for c in gear.CUBES[:8]]),
            ('more blocks', [(c['id'], ours('block', c['id'])) for c in gear.CUBES[8:]])]


def sheet_round2(v):
    import gear2
    n = lambda *ks: [(k, ours('item', k)) for k in ks]
    vv = lambda *ks: [(k, v.item(k)) for k in ks]
    return [
        ('vanilla small items', vv('flint', 'brick', 'iron_nugget', 'paper', 'string', 'lead', 'arrow', 'spectral_arrow')),
        ('whetstones', n(*[w['id'] for w in gear2.WHETS])),
        ('arrows, bolts', n(*[a['id'] for a in gear2.AMMO])),
        ('vanilla bundles etc', vv('bundle', 'brown_bundle', 'fishing_rod', 'spyglass', 'leather_chestplate', 'leather_helmet', 'elytra')),
        ('bandages, kits, pouches', n('bandage', 'hunters_dressing', 'armourers_kit', 'hidewrights_kit', 'hide_satchel', 'batskin_quiver', 'herb_pouch', 'rope')),
        ('hook, worn, lanterns', n('grappling_hook', 'travelling_cloak', 'wraith_mantle', 'miners_headlamp', 'silver_lantern', 'moonsteel_lantern', 'sunstone_lantern')),
        ('vanilla lanterns, food', [('lantern', v.item('lantern')), ('soul_lantern', v.item('soul_lantern')), ('beef', v.item('beef')), ('cooked_beef', v.item('cooked_beef')), ('rabbit_stew', v.item('rabbit_stew')), ('beetroot_soup', v.item('beetroot_soup')), ('rotten_flesh', v.item('rotten_flesh')), ('dried_kelp', v.item('dried_kelp'))]),
        ('larder, lumps', n('raw_beast_meat', 'beast_jerky', 'root_stew', *['purified_' + k for k in ('silver', 'spirit_iron', 'frostgold', 'moonsteel')])),
        ('vanilla ore, rings', vv('raw_iron', 'raw_gold', 'iron_ingot', 'gold_ingot', 'copper_ingot', 'gold_nugget', 'name_tag', 'nautilus_shell')),
        ('charms', n('bone_ring', 'wolfhide_belt', 'membrane_charm', 'shroud_pin', 'chitin_clasp')),
        ('blocks (own, vanilla)', [(k, ours('block', k)) for k in ('rope_ladder', 'forge_bench_top', 'forge_bench_side', 'silver_lantern')] + [('ladder', v.block('ladder')), ('smithing_table_top', v.block('smithing_table_top')), ('anvil_top', v.block('anvil_top')), ('lantern', v.block('lantern').crop((0, 0, 16, 16)))]),
    ]


def sheet_tools(v):
    from tex_tools_gear import build
    imgs = build()
    mats = ['frostgold', 'silver', 'spirit_iron', 'vermilion', 'bloodstone', 'moonsteel', 'sunstone', 'gehenite']
    van = {'wooden': 'wood', 'stone': 'stone', 'iron': 'iron', 'golden': 'gold', 'diamond': 'diamond', 'netherite': 'netherite', 'copper': 'copper'}
    rows = []
    for kind in ('pickaxe', 'axe', 'shovel', 'hoe'):
        rows.append((kind + ' vanilla', [(c, v.item(f'{p}_{kind}')) for p, c in van.items()]))
        rows.append((kind + ' noctis', [(m, imgs[f'{m}_{kind}']) for m in mats]))
    return rows


def sheet_armour(v, which):
    from tex_armor_gear import build, ORE, MOB
    imgs = build()[0]
    sets = ORE if which == 'ore' else MOB
    rows = [('vanilla iron', [(p, v.item(f'iron_{p}')) for p in ('helmet', 'chestplate', 'leggings', 'boots')]
            + [(p, v.item(f'netherite_{p}')) for p in ('helmet', 'chestplate', 'leggings', 'boots')]
            + [(p, v.item(f'leather_{p}')) for p in ('helmet', 'chestplate', 'leggings', 'boots')])]
    for s in sets:
        rows.append((s, [(p, imgs[f'{s}_{p}']) for p in ('helmet', 'chestplate', 'leggings', 'boots')]))
    return rows


def layers(v, path, scale=6):
    from tex_armor_gear import build, ORE, MOB
    lay = build()[1]
    font = ImageFont.load_default()
    names = ORE + MOB
    van = [('iron', v.get('entity/equipment/humanoid/iron.png'), v.get('entity/equipment/humanoid_leggings/iron.png')),
           ('netherite', v.get('entity/equipment/humanoid/netherite.png'), v.get('entity/equipment/humanoid_leggings/netherite.png'))]
    items = van + [(n, lay[n][0], lay[n][1]) for n in names]
    cols = 3
    cw, ch = 64 * scale * 2 + 12, 32 * scale + 18
    rowsn = (len(items) + cols - 1) // cols
    sh = Image.new('RGBA', (cols * cw, rowsn * ch), BG)
    d = ImageDraw.Draw(sh)
    for i, (n, a, b) in enumerate(items):
        x, y = (i % cols) * cw, (i // cols) * ch
        d.text((x + 4, y + 2), n, fill=(230, 230, 240, 255), font=font)
        sh.alpha_composite(a.resize((64 * scale, 32 * scale), Image.NEAREST), (x + 2, y + 14))
        sh.alpha_composite(b.resize((64 * scale, 32 * scale), Image.NEAREST), (x + 64 * scale + 8, y + 14))
    sh.convert('RGB').save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('what', choices=['materials', 'tools', 'armour', 'mobs', 'layers', 'extras', 'round2'])
    ap.add_argument('out')
    ap.add_argument('--jar', default=str(DEFAULT_JAR))
    ap.add_argument('--scale', type=int, default=8)
    a = ap.parse_args()
    v = Vanilla(a.jar)
    if a.what == 'layers':
        layers(v, a.out, a.scale)
    else:
        rows = {'materials': lambda: sheet_materials(v), 'tools': lambda: sheet_tools(v), 'armour': lambda: sheet_armour(v, 'ore'), 'mobs': lambda: sheet_armour(v, 'mob'), 'extras': lambda: sheet_extras(v), 'round2': lambda: sheet_round2(v)}[a.what]()
        sheet(a.what + ': new next to vanilla (8x, and 1x at the right)', rows, a.out, a.scale)
    print('wrote', a.out)


if __name__ == '__main__':
    main()
