"""Review sheet for the polish pass: accessories, runes with their four qualities, brews, effects and
vanilla references at real size and 8x. Writes docs/gallery/polish-0.3.png.
Run: python tools/gaps_sheet.py"""
import re
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
ITEM = ROOT / 'src/main/resources/assets/noctis/textures/item'
EFFECT = ROOT / 'src/main/resources/assets/noctis/textures/mob_effect'
JAR = Path.home() / '.gradle/caches/neoformruntime/artifacts/minecraft_26.1_client.jar'
OUT = ROOT / 'docs/gallery/polish-0.3.png'


def vanilla(name, kind='item'):
    with zipfile.ZipFile(JAR) as z:
        import io
        return Image.open(io.BytesIO(z.read(f'assets/minecraft/textures/{kind}/{name}.png'))).convert('RGBA')


def load(p):
    return Image.open(p).convert('RGBA') if Path(p).exists() else None


def acc_ids():
    src = (ROOT / 'src/main/java/br/noctis/Accessories.java').read_text(encoding='utf8')
    return re.findall(r'    p\("(\w+)", T\.n', src)


def main():
    scale, pad, label_h = 8, 6, 12
    rows = []
    ids = acc_ids()
    rows.append(('Accessories (27 new) beside vanilla gold ingot, amethyst shard, name tag, totem, ender eye',
                 [load(ITEM / f'{i}.png') for i in ids] + [vanilla(n) for n in ('gold_ingot', 'amethyst_shard', 'name_tag', 'totem_of_undying', 'ender_eye')]))
    old = ['fang_pendant', 'pelt_totem', 'grave_charm', 'ghostlight_locket', 'rimeheart_amulet', 'bone_ward', 'ember_heart', 'zealots_seal', 'blood_moon_pendant', 'wolfking_torc', 'inquisitor_rosary', 'seraph_feather']
    rows.append(('Original amulets', [load(ITEM / f'{i}.png') for i in old]))
    for rune in ('fang', 'venom', 'stag', 'claret', 'hex', 'frenzy'):
        rows.append((f'Rune {rune}: plain, cracked, flawless, radiant', [load(ITEM / f'rune_{rune}{s}.png') for s in ('', '_cracked', '_flawless', '_radiant')]))
    brews = ['antivenom_vial', 'rosewater_vial', 'feverfew_tincture', 'garlic_flask', 'wolfsbane_flask', 'royal_vintage', 'elder_draught', 'eternal_decoction', 'alchemist_satchel']
    rows.append(('Brews beside vanilla potion, splash potion, glass bottle, experience bottle',
                 [load(ITEM / f'{i}.png') for i in brews] + [vanilla(n) for n in ('potion', 'splash_potion', 'glass_bottle', 'experience_bottle')]))
    fx = ['bleeding', 'silver_poison', 'garlic_burn', 'blood_fever', 'moon_madness']
    rows.append(('Effects beside vanilla poison, wither, weakness',
                 [load(EFFECT / f'{i}.png') for i in fx] + [vanilla(n, 'mob_effect') for n in ('poison', 'wither', 'weakness')]))
    cell = 18 * scale
    width = max(len([i for i in imgs if i]) for _, imgs in rows) * (cell + pad) + pad
    width = min(width, 7000)
    per_row = (width - pad) // (cell + pad)
    height = pad
    plan = []
    for title, imgs in rows:
        imgs = [i for i in imgs if i]
        lines = (len(imgs) + per_row - 1) // per_row
        plan.append((title, imgs, height))
        height += label_h + lines * (cell + pad)
    sheet = Image.new('RGBA', (width, height + pad), (24, 18, 30, 255))
    d = ImageDraw.Draw(sheet)
    for title, imgs, y0 in plan:
        d.text((pad, y0), title, fill=(220, 210, 235, 255))
        for n, im in enumerate(imgs):
            x = pad + (n % per_row) * (cell + pad)
            y = y0 + label_h + (n // per_row) * (cell + pad)
            big = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
            sheet.alpha_composite(big, (x + (cell - big.width) // 2, y + (cell - big.height) // 2))
            small = im
            sheet.alpha_composite(small, (x, y))
    sheet.convert('RGB').save(OUT)
    print('wrote', OUT, sheet.size)


if __name__ == '__main__':
    main()
