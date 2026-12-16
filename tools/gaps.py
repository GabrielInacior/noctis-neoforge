"""Generator of the polish pass ("generic gaps"): everything under data/ and assets/ that the Java of
Polish.java, Enchants.java, Runes.java, Forge.java, Accessories.java and Brews.java expects.

    python tools/gaps.py

Writes (all owned by this file, safe to regenerate):
  enchantments   data/noctis/enchantment/*.json, tags noctis:/minecraft: for enchantments, exclusive sets
  item tags      vanilla armour, sword and enchantable tags extended with every Noctis blade and armour
                 piece so Protection, Mending and Unbreaking apply; entity tags (undead, bosses, clans)
  items          item json, models, textures: 18 new runes with four qualities, 27 accessories, brews,
                 satchel, the Cauldron of Blood and the Sanguine Anvil, effect icons
  recipes        runes, accessories, cures, satchel, anvil, cauldron
  integration    villager trades, wandering trader, cartographer maps, loot injection, advancements
  lang           en_us and pt_br (read-modify-write), potion and tipped arrow names
The Java files are the source of truth for ids, names and colours: this file reads them.
"""
import json, re, sys, os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gaps_art as art
from atelier import draw, save, ROOT, TEX
from PIL import Image

RES = ROOT / 'src/main/resources'
A = RES / 'assets/noctis'
D = RES / 'data/noctis'
V = RES / 'data/minecraft'
JAVA = ROOT / 'src/main/java/br/noctis'
NO = lambda i: 'noctis:' + i


def put(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + '\n', encoding='utf8')


def read_json(path, default=None):
    path = Path(path)
    return json.loads(path.read_text(encoding='utf8')) if path.exists() else default


EN, PT = {}, {}


def lang(key, en, pt=None):
    EN[key] = en
    if pt:
        PT[key] = pt


# ================================================================ the Java is the source of truth
def parse_accessories():
    src = (JAVA / 'Accessories.java').read_text(encoding='utf8')
    out = []
    rx = re.compile(r'\n\s+p\("(\w+)", T\.n\("([^"]+)"\), (\w+), (\d+), (\d), 0x([0-9a-f]+), "(\w*)", T\.n\("([^"]+)"\)')
    for m in rx.finditer(src):
        out.append(dict(id=m[1], name=m[2], cat=m[3], level=int(m[4]), pact=int(m[5]), color=int(m[6], 16), set=m[7], info=m[8]))
    return out


def parse_runes():
    src = (JAVA / 'Runes.java').read_text(encoding='utf8')
    out = []
    # d(id, name, colour, ...), pact(id, name, colour, pact, ...) and clan(id, name, colour, line, ...)
    for m in re.finditer(r'\n\s+(d|pact|clan)\("(\w+)", T\.n\("([^"]+)"\), (?:\d+, )?0x([0-9a-f]+)', src):
        out.append(dict(kind=m[1], id=m[2], name=m[3], color=int(m[4], 16)))
    return out


def parse_enchants():
    src = (JAVA / 'Enchants.java').read_text(encoding='utf8')
    out = {}
    for m in re.finditer(r'for \(String id : new String\[\] \{([^}]*)\}\) SCHOOL\.put\(id, (\d)\);', src):
        for i in re.findall(r'"(\w+)"', m[1]):
            out[i] = int(m[2])
    return out


ACC = parse_accessories()
RUNES = parse_runes()
SCHOOL = parse_enchants()
assert len(ACC) == 27, len(ACC)
assert len(RUNES) == 33, len(RUNES)
assert len(SCHOOL) == 19, len(SCHOOL)

CAT_NAME = {'AMULET': 'Amulet', 'RING': 'Ring', 'CHARM': 'Charm', 'BELT': 'Belt', 'PIN': 'Cloak Pin', 'RELIC': 'Relic'}
LINES = ['vesper', 'strigoi', 'lilin', 'draugr', 'frost', 'moonhowl', 'bloodmaw', 'thornhide', 'dawn', 'gunwarden', 'arcanum', 'nightblade', 'bjorn']


# ================================================================ items
def item_json(model):
    return dict(model=dict(type='minecraft:model', model=NO('item/' + model)))


def simple_item(id, name, pt=None, parent='minecraft:item/generated'):
    put(A / 'items' / (id + '.json'), item_json(id))
    put(A / 'models/item' / (id + '.json'), dict(parent=parent, textures=dict(layer0=NO('item/' + id))))
    lang('item.noctis.' + id, name, pt)


def block_item(id, name, pt=None, items=True):
    if items:
        put(A / 'items' / (id + '.json'), dict(model=dict(type='minecraft:model', model=NO('block/' + id))))
    lang('block.noctis.' + id, name, pt)


PT_ACC = {
    'sanguine_signet': 'Sinete Sanguíneo', 'crimson_cincture': 'Cinturão Carmesim', 'bloodrose_clasp': 'Fecho de Rosa de Sangue', 'vein_charm': 'Amuleto das Veias',
    'howlers_band': 'Aliança do Uivador', 'pelt_girdle': 'Cinto de Pelagem', 'moon_tooth_brooch': 'Broche do Dente Lunar', 'packmate_charm': 'Amuleto do Companheiro de Matilha',
    'silver_seal_ring': 'Anel de Selo de Prata', 'bandolier_belt': 'Cinto Bandoleira', 'sunburst_pin': 'Alfinete Solar', 'hunters_token': 'Ficha do Caçador',
    'garlic_charm': 'Amuleto de Alho', 'wolfsbane_sachet': 'Sachê de Acônito', 'vermilion_band': 'Aliança Vermelhão', 'blaze_sash': 'Faixa Flamejante',
    'wither_rose_pin': 'Alfinete da Rosa Murcha', 'cinder_charm': 'Amuleto de Cinzas', 'eclipse_reliquary': 'Relicário do Eclipse', 'nyx_tear': 'Lágrima de Nyx',
    'garnet_signet': 'Sinete de Granada', 'veil_silver_ring': 'Anel de Prata do Véu', 'cinder_opal_band': 'Aliança de Opala de Brasa', 'iolite_ring': 'Anel de Iolita',
    'gehenite_girdle': 'Cinturão de Gehenita', 'umbral_quartz_clasp': 'Fecho de Quartzo Umbral', 'kings_signet': 'Sinete do Rei',
}


def accessories():
    icons = art.accessory_icons({a['id']: a['color'] for a in ACC})
    for a in ACC:
        save('item', a['id'], icons[a['id']])
        simple_item(a['id'], a['name'], PT_ACC[a['id']])


# ---------------------------------------------------------------- runes
PT_RUNES = {
    'venom': 'Veneno', 'stag': 'Cervo', 'tide': 'Maré', 'feather': 'Pluma', 'gloam': 'Lusco-Fusco', 'brand': 'Marca',
    'claret': 'Clarete', 'miasma': 'Miasma', 'hex': 'Maldição', 'barrow': 'Túmulo', 'hoarfrost': 'Geada', 'lunar': 'Lunar',
    'frenzy': 'Frenesi', 'briar': 'Sarça', 'aurora': 'Aurora', 'powder': 'Pólvora', 'sigil': 'Sigilo', 'shade': 'Sombra',
}
PT_Q = {'cracked': 'Rachada', 'flawless': 'Impecável', 'radiant': 'Radiante'}


def runes():
    art.GLYPH['stag'] = ["#....#", "##..##", ".#..#.", "##..##", ".####.", "..##..", "..##..", "..##.."]
    blank = Image.open(TEX / 'item/blank_rune.png').convert('RGBA')
    obsid = draw(art.TABLET, 'obsid')
    for r in RUNES:
        clan = r['kind'] == 'clan' or r['id'] in ('sanguis', 'lupus', 'sol')
        path = TEX / 'item' / ('rune_' + r['id'] + '.png')
        if r['id'] in art.GLYPH:
            base = art.rune_base(r['id'], r['color'], r['kind'] == 'clan')
            save('item', 'rune_' + r['id'], base)
        else:
            base = Image.open(path).convert('RGBA')
        tablet = obsid if clan else blank
        for q in ('cracked', 'flawless', 'radiant'):
            save('item', f'rune_{r["id"]}_{q}', art.rune_quality(base, tablet, q))
            put(A / 'models/item' / f'rune_{r["id"]}_{q}.json', dict(parent='minecraft:item/generated', textures=dict(layer0=NO(f'item/rune_{r["id"]}_{q}'))))
        # one item definition, the quality chosen by the first custom model data string (Runes.stack)
        put(A / 'items' / ('rune_' + r['id'] + '.json'), dict(model=dict(
            type='minecraft:select', property='minecraft:custom_model_data', index=0,
            cases=[dict(when=q, model=dict(type='minecraft:model', model=NO(f'item/rune_{r["id"]}_{q}'))) for q in ('cracked', 'flawless', 'radiant')],
            fallback=dict(type='minecraft:model', model=NO('item/rune_' + r['id'])))))
        put(A / 'models/item' / ('rune_' + r['id'] + '.json'), dict(parent='minecraft:item/generated', textures=dict(layer0=NO('item/rune_' + r['id']))))
        if r['id'] in PT_RUNES:
            lang('item.noctis.rune_' + r['id'], 'Rune of ' + r['name'], 'Runa de ' + PT_RUNES[r['id']])
        for q in ('cracked', 'flawless', 'radiant'):
            pass


# ---------------------------------------------------------------- brews
BREW_ITEMS = {
    # id: (shape, colour, name, pt)
    'antivenom_vial': ('vial', 0x58c878, 'Antivenom Vial', 'Frasco de Antiveneno'),
    'rosewater_vial': ('vial', 0xff8aa8, 'Rosewater Vial', 'Frasco de Água de Rosas'),
    'feverfew_tincture': ('vial', 0xf4d36a, 'Feverfew Tincture', 'Tintura de Matricária'),
    'garlic_flask': ('round', 0xe8e0b8, 'Garlic Flask', 'Frasco de Alho'),
    'wolfsbane_flask': ('round', 0x6a8aff, 'Wolfsbane Flask', 'Frasco de Acônito'),
    'royal_vintage': ('decanter', 0xc0182f, 'Royal Vintage', 'Safra Real'),
    'elder_draught': ('round', 0x88d0ee, "Elder's Draught", 'Poção do Ancião'),
    'eternal_decoction': ('conical', 0xf9c84c, 'Eternal Decoction', 'Decocção Eterna'),
}
SPARK = [(13, 3), (14, 4), (2, 5), (3, 4), (13, 12), (2, 12)]


def brews():
    for id, (shape, color, name, pt) in BREW_ITEMS.items():
        rows = art.bottle(shape)
        gem = art.tones(color)
        if id == 'royal_vintage':
            rows = [list(r) for r in rows]
            for x, y, k in [(7, 11, 'E'), (8, 11, 'D'), (6, 12, 'D'), (9, 12, 'C'), (7, 13, 'C'), (8, 13, 'B'), (7, 5, 'F'), (8, 5, 'D')]:
                rows[y][x] = k
            rows = [''.join(r) for r in rows]
        im = draw(rows, 'glass', gem, 'gold' if id in ('royal_vintage', 'eternal_decoction') else 'wood')
        if id in ('royal_vintage', 'elder_draught', 'eternal_decoction'):
            for x, y in SPARK[:4]:
                if im.getpixel((x, y))[3] == 0:
                    im.putpixel((x, y), (255, 244, 190, 255))
        if id.endswith('_flask'):
            # thrown flasks wear a rope band
            for x in range(4, 12):
                px = im.getpixel((x, 9))
                if px[3] and x % 2 == 0:
                    im.putpixel((x, 9), (126, 90, 46, 255))
        save('item', id, im)
        simple_item(id, name, pt)
    save('item', 'alchemist_satchel', draw(art.satchel(), 'leather', 'brass', 'brass'))
    simple_item('alchemist_satchel', "Alchemist's Satchel", 'Bolsa do Alquimista')


# ---------------------------------------------------------------- effect icons
FX = {
    'bleeding': ('Bleeding', 'Sangramento'), 'silver_poison': ('Silver Poison', 'Veneno de Prata'), 'garlic_burn': ('Garlic Burn', 'Queimadura de Alho'),
    'blood_fever': ('Blood Fever', 'Febre de Sangue'), 'moon_madness': ('Moon Madness', 'Loucura Lunar'),
}


def effects():
    for id, im in art.effect_icons().items():
        save('mob_effect', id, im)
        lang('effect.noctis.' + id, FX[id][0], FX[id][1])
    # potions: every Noctis potion name in the four bottle kinds, the tipped arrow was missing from the first pass
    names = {'moonfury': ('Moonfury', 'Fúria Lunar'), 'silver_poison': FX['silver_poison'], 'bleeding': FX['bleeding'], 'blood_fever': FX['blood_fever'],
             'moon_madness': FX['moon_madness'], 'garlic_ward': ('Garlic Ward', 'Proteção de Alho'), 'bane': ('Bane', 'Perdição'),
             'owlsight': ('Owlsight', 'Visão de Coruja'), 'barkskin': ('Barkskin', 'Pele de Casca')}
    for id, (en, pt) in names.items():
        for kind, fmt_en, fmt_pt in (('potion', 'Potion of %s', 'Poção de %s'), ('splash_potion', 'Splash Potion of %s', 'Poção Arremessável de %s'),
                                     ('lingering_potion', 'Lingering Potion of %s', 'Poção Persistente de %s'), ('tipped_arrow', 'Arrow of %s', 'Flecha de %s')):
            lang(f'item.minecraft.{kind}.effect.{id}', fmt_en % en, fmt_pt % pt)


# ---------------------------------------------------------------- blocks
def vanilla_png(path):
    import zipfile
    jar = os.environ.get('NOCTIS_CLIENT_JAR', str(Path.home() / '.gradle/caches/neoformruntime/artifacts/minecraft_26.1_client.jar'))
    with zipfile.ZipFile(jar) as z:
        import io
        return Image.open(io.BytesIO(z.read(path))).convert('RGBA')


def retint(im, ramp_name, accent=None):
    """Map the luminance of a vanilla texture onto one of our ramps."""
    ramp = art.RAMPS[ramp_name]
    out = Image.new('RGBA', im.size)
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = im.getpixel((x, y))
            if not a:
                continue
            lum = (r * .3 + g * .59 + b * .11) / 255
            k = ramp[max(0, min(5, int(lum * 5.99)))]
            out.putpixel((x, y), art.rgb(k) if hasattr(art, 'rgb') else tuple(int(k[i:i + 2], 16) for i in (1, 3, 5)) + (255,))
    return out


def hexrgb(k):
    return tuple(int(k[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


def retint2(im, ramp_name):
    ramp = art.RAMPS[ramp_name]
    out = Image.new('RGBA', im.size)
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = im.getpixel((x, y))
            if not a:
                continue
            lum = (r * .3 + g * .59 + b * .11) / 255
            out.putpixel((x, y), hexrgb(ramp[max(0, min(5, int(lum * 5.99)))]))
    return out


def blocks():
    # ---- Cauldron of Blood: the vanilla cauldron geometry, black iron with a gilt rim, blood inside
    for part in ('side', 'top', 'bottom', 'inner'):
        im = retint2(vanilla_png(f'assets/minecraft/textures/block/cauldron_{part}.png'), 'blackiron')
        if part == 'top':
            for x in range(im.width):
                for y in (0, 15):
                    r, g, b, a = im.getpixel((x, y))
                    im.putpixel((x, y), hexrgb(art.RAMPS['gold'][3 if x % 4 else 4]))
        save('block', f'blood_cauldron_{part}', im)
    blood = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            t = ((x * 3 + y * 5) % 7 == 0) + ((x + y * 2) % 9 == 0)
            blood.putpixel((x, y), hexrgb(art.RAMPS['blood'][2 + min(2, t + (y < 3))]))
    save('block', 'blood_cauldron_content', blood)
    textures = dict(top=NO('block/blood_cauldron_top'), bottom=NO('block/blood_cauldron_bottom'), side=NO('block/blood_cauldron_side'),
                    inside=NO('block/blood_cauldron_inner'), particle=NO('block/blood_cauldron_side'), content=NO('block/blood_cauldron_content'))
    put(A / 'models/block/blood_cauldron.json', dict(parent='minecraft:block/cauldron', textures={k: v for k, v in textures.items() if k != 'content'}))
    states = {'level=0': NO('block/blood_cauldron')}
    for lvl, tpl in ((1, 'template_cauldron_level1'), (2, 'template_cauldron_level2'), (3, 'template_cauldron_full')):
        n = f'blood_cauldron_level{lvl}'
        put(A / 'models/block' / (n + '.json'), dict(parent='minecraft:block/' + tpl, textures=textures))
        states[f'level={lvl}'] = NO('block/' + n)
    put(A / 'blockstates/blood_cauldron.json', dict(variants={k: dict(model=v) for k, v in states.items()}))
    put(A / 'items/blood_cauldron.json', dict(model=dict(type='minecraft:model', model=NO('item/blood_cauldron'))))
    put(A / 'models/item/blood_cauldron.json', dict(parent='minecraft:item/generated', textures=dict(layer0='minecraft:item/cauldron')))
    # an inventory icon of our own, so the item is not the vanilla cauldron
    icon = retint2(vanilla_png('assets/minecraft/textures/item/cauldron.png'), 'blackiron')
    for x in range(3, 13):
        for y in range(5, 7):
            if icon.getpixel((x, y))[3] and icon.getpixel((x, y))[0] < 60:
                pass
    for (x, y) in [(5, 6), (6, 6), (7, 6), (8, 6), (9, 6), (10, 6)]:
        icon.putpixel((x, y), hexrgb(art.RAMPS['blood'][3 if x % 2 else 4]))
    save('item', 'blood_cauldron', icon)
    put(A / 'models/item/blood_cauldron.json', dict(parent='minecraft:item/generated', textures=dict(layer0=NO('item/blood_cauldron'))))
    block_item('blood_cauldron', 'Cauldron of Blood', 'Caldeirão de Sangue', items=False)
    put(D / 'loot_table/blocks/blood_cauldron.json', loot_self('blood_cauldron'))

    # ---- Sanguine Anvil: the vanilla anvil in black iron with a blood channel on the face
    body = retint2(vanilla_png('assets/minecraft/textures/block/anvil.png'), 'blackiron')
    top = retint2(vanilla_png('assets/minecraft/textures/block/anvil_top.png'), 'blackiron')
    for x in range(3, 13):
        top.putpixel((x, 7), hexrgb(art.RAMPS['blood'][3]))
        top.putpixel((x, 8), hexrgb(art.RAMPS['blood'][2 if x % 2 else 4]))
    for y in range(0, 16, 5):
        for x in range(16):
            if body.getpixel((x, y))[3] and x % 3 == 0:
                body.putpixel((x, y), hexrgb(art.RAMPS['oxblood'][4]))
    save('block', 'sanguine_anvil_body', body)
    save('block', 'sanguine_anvil_top', top)
    put(A / 'models/block/sanguine_anvil.json', dict(parent='minecraft:block/template_anvil', textures=dict(
        top=NO('block/sanguine_anvil_top'), body=NO('block/sanguine_anvil_body'), particle=NO('block/sanguine_anvil_body'))))
    put(A / 'blockstates/sanguine_anvil.json', dict(variants={
        'facing=east': dict(model=NO('block/sanguine_anvil'), y=270), 'facing=north': dict(model=NO('block/sanguine_anvil'), y=180),
        'facing=south': dict(model=NO('block/sanguine_anvil')), 'facing=west': dict(model=NO('block/sanguine_anvil'), y=90)}))
    put(A / 'items/sanguine_anvil.json', dict(model=dict(type='minecraft:model', model=NO('block/sanguine_anvil'))))
    block_item('sanguine_anvil', 'Sanguine Anvil', 'Bigorna Sanguínea')
    put(D / 'loot_table/blocks/sanguine_anvil.json', loot_self('sanguine_anvil'))
    for tag in ('mineable/pickaxe', 'needs_iron_tool'):
        p = V / 'tags/block' / (tag + '.json')
        v = read_json(p, dict(replace=False, values=[]))
        v['values'] = list(dict.fromkeys(v['values'] + [NO('blood_cauldron'), NO('sanguine_anvil')]))
        put(p, v)


def loot_self(id):
    return dict(type='minecraft:block', pools=[dict(rolls=1, entries=[dict(type='minecraft:item', name=NO(id))], conditions=[dict(condition='minecraft:survives_explosion')])],
                random_sequence='noctis:blocks/' + id)


# ================================================================ recipes
def recipe(id, ingredients, count=1, folder=''):
    put(D / 'recipe' / folder / (id + '.json'), dict(type='minecraft:crafting_shapeless', category='misc', ingredients=ingredients, result=dict(id=NO(id), count=count) if count != 1 else dict(id=NO(id))))


def shaped(id, pattern, key, count=1):
    put(D / 'recipe' / (id + '.json'), dict(type='minecraft:crafting_shaped', category='misc', key=key, pattern=pattern, result=dict(id=NO(id), count=count) if count != 1 else dict(id=NO(id))))


M = lambda i: 'minecraft:' + i

RUNE_RECIPES = {
    'venom': [M('fermented_spider_eye')], 'stag': [M('rabbit_foot')], 'tide': [M('prismarine_shard')], 'feather': [M('feather'), M('feather')],
    'gloam': [M('glow_ink_sac')], 'brand': [M('blaze_powder')],
    'claret': [NO('blood_vial'), NO('hemolite')], 'miasma': [NO('nightshade'), NO('cursed_bone')], 'hex': [NO('mandrake'), NO('royal_garnet')],
    'barrow': [NO('cursed_bone'), NO('grave_dust')], 'hoarfrost': [M('blue_ice'), NO('ichor')], 'lunar': [NO('moonpetal'), NO('silver_ingot')],
    'frenzy': [NO('beast_pelt'), NO('blood_vial')], 'briar': [M('vine'), NO('mandrake')], 'aurora': [M('glowstone_dust'), NO('silver_ingot')],
    'powder': [M('gunpowder'), NO('silver_shot')], 'sigil': [M('lapis_lazuli'), NO('iolite')], 'shade': [M('phantom_membrane'), NO('ichor')],
}

ACC_RECIPES = {
    'sanguine_signet': [M('gold_ingot'), M('gold_ingot'), NO('blood_vial'), NO('vampire_fang')],
    'crimson_cincture': [M('leather'), M('leather'), M('gold_ingot'), NO('hemolite'), NO('blood_vial')],
    'bloodrose_clasp': [M('gold_ingot'), NO('hemolite'), NO('blood_vial'), NO('blood_vial'), M('poppy')],
    'vein_charm': [NO('ichor'), NO('royal_garnet'), NO('blood_vial'), M('string')],
    'howlers_band': [M('iron_ingot'), M('iron_ingot'), NO('beast_pelt'), M('bone')],
    'pelt_girdle': [NO('beast_pelt'), NO('beast_pelt'), NO('beast_pelt'), M('leather'), M('iron_ingot')],
    'moon_tooth_brooch': [NO('moonpetal'), M('bone'), NO('silver_ingot'), NO('beast_pelt')],
    'packmate_charm': [NO('moonpetal'), NO('moonpetal'), NO('beast_pelt'), NO('ichor')],
    'silver_seal_ring': [NO('silver_ingot'), NO('silver_ingot'), NO('silver_ingot'), NO('garlic')],
    'bandolier_belt': [M('leather'), M('leather'), NO('silver_ingot'), NO('silver_shot'), NO('silver_shot')],
    'sunburst_pin': [NO('silver_ingot'), M('gold_ingot'), M('glowstone_dust'), NO('garlic')],
    'hunters_token': [NO('silver_ingot'), NO('silver_ingot'), M('emerald'), NO('wolfsbane')],
    'garlic_charm': [NO('garlic'), NO('garlic'), NO('garlic'), M('string')],
    'wolfsbane_sachet': [NO('wolfsbane'), NO('wolfsbane'), NO('wolfsbane'), M('string'), M('leather')],
    'vermilion_band': [M('gold_ingot'), M('gold_ingot'), NO('hemolite'), M('magma_cream')],
    'blaze_sash': [M('blaze_rod'), M('blaze_rod'), M('leather'), M('leather'), M('gold_ingot')],
    'wither_rose_pin': [M('wither_rose'), M('gold_ingot'), NO('grave_dust'), NO('grave_dust')],
    'cinder_charm': [M('blaze_powder'), M('blaze_powder'), NO('ichor'), M('magma_cream')],
    'eclipse_reliquary': [NO('eclipse_shard'), NO('eclipse_shard'), NO('ichor'), NO('ichor'), M('amethyst_shard')],
    'nyx_tear': [NO('eclipse_shard'), M('ghast_tear'), NO('ichor'), M('ender_pearl')],
    'garnet_signet': [NO('royal_garnet'), NO('gehenite_ingot'), M('gold_ingot'), NO('ichor')],
    'veil_silver_ring': [NO('veil_silver'), NO('veil_silver'), NO('gehenite_ingot'), NO('ichor')],
    'cinder_opal_band': [NO('cinder_opal'), NO('cinder_opal'), NO('gehenite_ingot'), M('gold_ingot')],
    'iolite_ring': [NO('iolite'), NO('iolite'), NO('gehenite_ingot'), NO('silver_ingot')],
    'gehenite_girdle': [NO('gehenite_ingot'), NO('gehenite_ingot'), NO('gehenite_ingot'), M('leather'), M('leather')],
    'umbral_quartz_clasp': [NO('umbral_quartz'), NO('umbral_quartz'), NO('gehenite_ingot'), NO('ichor')],
    'kings_signet': [NO('royal_garnet'), NO('cinder_opal'), NO('veil_silver'), NO('gehenite_ingot'), NO('gehenite_ingot'), NO('eclipse_shard')],
}


def recipes():
    for id, extra in RUNE_RECIPES.items():
        recipe('rune_' + id, [NO('blank_rune')] + extra)
    for id, ing in ACC_RECIPES.items():
        recipe(id, ing)
    recipe('antivenom_vial', [M('glass_bottle'), NO('garlic'), NO('mandrake'), M('sugar')], 2)
    recipe('rosewater_vial', [M('glass_bottle'), M('rose_bush'), M('sugar')], 2)
    recipe('feverfew_tincture', [M('glass_bottle'), M('oxeye_daisy'), NO('moonpetal'), M('sugar')], 2)
    shaped('alchemist_satchel', ['LSL', 'LBL', 'LLL'], {'L': M('leather'), 'S': M('string'), 'B': M('glass_bottle')})
    recipe('blood_cauldron', [M('cauldron'), NO('blood_vial'), NO('blood_vial'), NO('hemolite'), NO('ichor')])
    recipe('sanguine_anvil', [M('anvil'), NO('blood_vial'), NO('blood_vial'), NO('blood_vial'), NO('ichor'), NO('ichor'), NO('hemolite')])


# ================================================================ enchantments
ENCH_NAMES = {
    'sanguine_edge': ('Sanguine Edge', 'Gume Sanguíneo', 'Heals you for 5% of the damage you deal, per level.', 'Cura você em 5% do dano causado, por nível.'),
    'bloodletting': ('Bloodletting', 'Sangria', 'Melee hits cause Bleeding.', 'Golpes corpo a corpo causam Sangramento.'),
    'veil': ('Veil', 'Véu', 'Worn: each level cuts the Exposure you gain by a fifth.', 'Vestido: cada nível reduz em um quinto a Exposição que você ganha.'),
    'thorned_skin': ('Thorned Skin', 'Pele de Espinhos', 'Worn: attackers may start Bleeding.', 'Vestido: quem ataca pode começar a sangrar.'),
    'bloodbound': ('Bloodbound', 'Pacto de Sangue', 'Held: more attack damage, paid for in maximum health.', 'Empunhado: mais dano de ataque, pago com vida máxima.'),
    'moonlit': ('Moonlit', 'Enluarado', 'Deals 1.5 extra damage per level at night.', 'Causa 1,5 de dano extra por nível à noite.'),
    'pack_hunter': ('Pack Hunter', 'Caçador de Matilha', 'Deals 0.75 extra damage per level for each ally within 8 blocks, up to four.', 'Causa 0,75 de dano extra por nível para cada aliado em 8 blocos, até quatro.'),
    'beast_hide': ('Beast Hide', 'Couro de Fera', 'Worn: +0.5 armor and 5% knockback resistance per level.', 'Vestido: +0,5 de armadura e 5% de resistência a repulsão por nível.'),
    'silver_bane': ('Silver Bane', 'Flagelo de Prata', 'Deals 2 extra damage per level to vampires and werewolves. From level III their wounds fester with Silver Poison.', 'Causa 2 de dano extra por nível a vampiros e lobisomens. A partir do nível III, as feridas infeccionam com Veneno de Prata.'),
    'hunters_mark': ('Hunter\'s Mark', 'Marca do Caçador', 'Hits mark the target as Glowing. Marked targets take 6% more damage per level.', 'Golpes marcam o alvo com Brilho. Alvos marcados sofrem 6% mais dano por nível.'),
    'silver_load': ('Silver Load', 'Carga de Prata', 'Projectiles deal 25% more damage per level to vampires and werewolves and inflict Silver Poison.', 'Projéteis causam 25% mais dano por nível a vampiros e lobisomens e causam Veneno de Prata.'),
    'hollow_point': ('Hollow Point', 'Ponta Oca', 'Projectiles deal 12% more damage per level to lightly armored targets.', 'Projéteis causam 12% mais dano por nível a alvos pouco blindados.'),
    'quickdraw': ('Quickdraw', 'Saque Rápido', 'Crossbows charge faster. Guns recover 12% faster per level.', 'Bestas carregam mais rápido. Armas de fogo se recuperam 12% mais rápido por nível.'),
    'ricochet': ('Ricochet', 'Ricochete', 'Projectiles have a 30% chance per level to bounce to a nearby foe for half damage.', 'Projéteis têm 30% de chance por nível de ricochetear para um inimigo próximo com metade do dano.'),
    'garlic_ward': ('Garlic Ward', 'Proteção de Alho', 'Worn: vampires hit you for 4% less per level and suffer Garlic Burn.', 'Vestido: vampiros causam 4% menos dano por nível e sofrem Queimadura de Alho.'),
    'gravebound': ('Gravebound', 'Ligado à Cova', 'Deals extra damage to the undead and may reap Grave Dust from them.', 'Causa dano extra a mortos-vivos e pode extrair Pó de Cova deles.'),
    'umbral_edge': ('Umbral Edge', 'Gume Umbral', 'Deals 20% more damage per level from behind, and 10% more while sneaking.', 'Causa 20% mais dano por nível pelas costas e 10% mais ao se agachar.'),
    'hearthfire': ('Hearthfire', 'Fogo do Lar', 'Worn: reduces fire damage. Three pieces at level III also quench the vampire sun.', 'Vestido: reduz dano de fogo. Três peças no nível III também apagam o sol dos vampiros.'),
    'nightwatch': ('Nightwatch', 'Vigília Noturna', 'Worn on the head: night vision after dark.', 'Vestido na cabeça: visão noturna depois do anoitecer.'),
}


def lin(base, per):
    return dict(type='minecraft:linear', base=base, per_level_above_first=per)


def cost(b, p):
    return dict(base=b, per_level_above_first=p)


def ench_def():
    sensitive = dict(condition='minecraft:entity_properties', entity='this', predicate=dict(type='#minecraft:sensitive_to_smite'))
    victim_is_bleeding_chance = dict(condition='minecraft:random_chance', chance=dict(type='minecraft:enchantment_level', amount=lin(.2, .2)))
    return {
        'sanguine_edge': dict(max=3, w=2, anvil=4, c=(12, 10, 40, 10), slots=['mainhand'], sup='#minecraft:enchantable/weapon', pri='#minecraft:enchantable/melee_weapon'),
        'bloodletting': dict(max=3, w=2, anvil=4, c=(10, 10, 36, 10), slots=['mainhand'], sup='#minecraft:enchantable/weapon', pri='#minecraft:enchantable/melee_weapon'),
        'veil': dict(max=3, w=2, anvil=4, c=(10, 12, 40, 12), slots=['armor'], sup='#minecraft:enchantable/armor', pri='#minecraft:enchantable/chest_armor'),
        'thorned_skin': dict(max=3, w=1, anvil=8, c=(14, 16, 56, 16), slots=['armor'], sup='#minecraft:enchantable/armor', pri='#minecraft:enchantable/chest_armor', excl='#noctis:exclusive/thorns',
                             effects={'minecraft:post_attack': [dict(
                                 affected='attacker', enchanted='victim',
                                 effect=dict(type='minecraft:apply_mob_effect', to_apply='noctis:bleeding', min_duration=lin(3, 1), max_duration=lin(5, 1), min_amplifier=0, max_amplifier=0),
                                 requirements=victim_is_bleeding_chance)]}),
        'bloodbound': dict(max=2, w=1, anvil=8, c=(20, 15, 60, 15), slots=['mainhand'], sup='#minecraft:enchantable/weapon', pri='#minecraft:enchantable/melee_weapon',
                           effects={'minecraft:attributes': [
                               dict(id='noctis:enchantment.bloodbound.damage', attribute='minecraft:attack_damage', operation='add_value', amount=lin(2.0, 1.5)),
                               dict(id='noctis:enchantment.bloodbound.health', attribute='minecraft:max_health', operation='add_value', amount=lin(-4.0, -4.0))]}),
        'moonlit': dict(max=3, w=2, anvil=4, c=(10, 10, 36, 10), slots=['mainhand'], sup='#minecraft:enchantable/weapon', pri='#minecraft:enchantable/melee_weapon'),
        'pack_hunter': dict(max=3, w=2, anvil=4, c=(10, 10, 36, 10), slots=['mainhand'], sup='#minecraft:enchantable/weapon', pri='#minecraft:enchantable/melee_weapon'),
        'beast_hide': dict(max=3, w=2, anvil=4, c=(8, 10, 34, 10), slots=['armor'], sup='#minecraft:enchantable/armor', pri='#minecraft:enchantable/chest_armor',
                           effects={'minecraft:attributes': [
                               dict(id='noctis:enchantment.beast_hide.armor', attribute='minecraft:armor', operation='add_value', amount=lin(.5, .5)),
                               dict(id='noctis:enchantment.beast_hide.knockback', attribute='minecraft:knockback_resistance', operation='add_value', amount=lin(.05, .05))]}),
        'silver_bane': dict(max=5, w=3, anvil=2, c=(8, 8, 28, 8), slots=['mainhand'], sup='#minecraft:enchantable/weapon', pri='#minecraft:enchantable/melee_weapon', excl='#minecraft:exclusive_set/damage'),
        'hunters_mark': dict(max=3, w=2, anvil=4, c=(10, 10, 36, 10), slots=['mainhand', 'offhand'], sup='#noctis:enchantable/ranged', pri='#noctis:enchantable/ranged'),
        'silver_load': dict(max=3, w=2, anvil=4, c=(12, 10, 38, 10), slots=['mainhand', 'offhand'], sup='#noctis:enchantable/ranged', pri='#noctis:enchantable/ranged', excl='#noctis:exclusive/ammo'),
        'hollow_point': dict(max=3, w=2, anvil=4, c=(12, 10, 38, 10), slots=['mainhand', 'offhand'], sup='#noctis:enchantable/ranged', pri='#noctis:enchantable/ranged', excl='#noctis:exclusive/ammo'),
        'quickdraw': dict(max=3, w=2, anvil=4, c=(12, 20, 50, 0), slots=['mainhand', 'offhand'], sup='#noctis:enchantable/gun_or_crossbow', pri='#noctis:enchantable/gun_or_crossbow', excl='#noctis:exclusive/quickdraw',
                          effects={'minecraft:crossbow_charge_time': dict(type='minecraft:add', value=lin(-.2, -.2))}),
        'ricochet': dict(max=2, w=1, anvil=8, c=(16, 14, 46, 14), slots=['mainhand', 'offhand'], sup='#noctis:enchantable/ranged', pri='#noctis:enchantable/ranged'),
        'garlic_ward': dict(max=3, w=2, anvil=4, c=(10, 10, 36, 10), slots=['armor'], sup='#minecraft:enchantable/armor', pri='#minecraft:enchantable/chest_armor'),
        'gravebound': dict(max=3, w=3, anvil=2, c=(8, 10, 30, 10), slots=['mainhand'], sup='#minecraft:enchantable/weapon', pri='#minecraft:enchantable/melee_weapon', excl='#minecraft:exclusive_set/damage',
                           effects={'minecraft:damage': [dict(effect=dict(type='minecraft:add', value=lin(1.5, 1.5)), requirements=sensitive)]}),
        'umbral_edge': dict(max=3, w=2, anvil=4, c=(10, 10, 36, 10), slots=['mainhand'], sup='#minecraft:enchantable/weapon', pri='#minecraft:enchantable/sharp_weapon'),
        'hearthfire': dict(max=3, w=3, anvil=2, c=(10, 8, 30, 8), slots=['armor'], sup='#minecraft:enchantable/armor', pri='#minecraft:enchantable/chest_armor', excl='#noctis:exclusive/fire',
                           effects={'minecraft:damage_protection': [dict(
                               effect=dict(type='minecraft:add', value=lin(1.5, 1.5)),
                               requirements=dict(condition='minecraft:damage_source_properties', predicate=dict(tags=[dict(id='minecraft:is_fire', expected=True), dict(id='minecraft:bypasses_invulnerability', expected=False)])))]}),
        'nightwatch': dict(max=1, w=2, anvil=4, c=(14, 0, 40, 0), slots=['head'], sup='#minecraft:enchantable/head_armor', pri='#minecraft:enchantable/head_armor'),
    }


def enchantments():
    d = ench_def()
    assert set(d) == set(SCHOOL) == set(ENCH_NAMES), (set(d) ^ set(SCHOOL), set(ENCH_NAMES) ^ set(d))
    for id, e in d.items():
        body = dict(description=dict(translate=f'enchantment.noctis.{id}'), supported_items=e['sup'], weight=e['w'], max_level=e['max'],
                    min_cost=cost(e['c'][0], e['c'][1]), max_cost=cost(e['c'][2], e['c'][3]), anvil_cost=e['anvil'], slots=e['slots'], effects=e.get('effects', {}))
        if e.get('pri'):
            body['primary_items'] = e['pri']
        if e.get('excl'):
            body['exclusive_set'] = e['excl']
        put(D / 'enchantment' / (id + '.json'), body)
        en, pt, den, dpt = ENCH_NAMES[id]
        lang(f'enchantment.noctis.{id}', en, pt)
        lang(f'enchantment.noctis.{id}.desc', den, dpt)
    shared = [i for i, s in SCHOOL.items() if s == 0]
    allid = list(SCHOOL)
    tags = V / 'tags/enchantment'
    ids = lambda xs: [NO(x) for x in xs]
    def add(path, values):
        v = read_json(path, dict(replace=False, values=[]))
        v['values'] = list(dict.fromkeys(v['values'] + values))
        put(path, v)
    add(tags / 'tradeable.json', ids(shared))
    add(tags / 'in_enchanting_table.json', ids(shared))
    add(tags / 'non_treasure.json', ids(shared))
    add(tags / 'curse.json', ids(['bloodbound']))
    add(tags / 'exclusive_set/damage.json', ids(['silver_bane', 'gravebound']))
    put(D / 'tags/enchantment/tradeable.json', dict(replace=False, values=ids([i for i in allid if i != 'bloodbound'])))
    put(D / 'tags/enchantment/in_dungeon_loot.json', dict(replace=False, values=ids(allid)))
    for school, name in ((1, 'blood'), (2, 'wild'), (3, 'hunt')):
        put(D / 'tags/enchantment' / f'school_{name}.json', dict(replace=False, values=ids([i for i in allid if SCHOOL[i] == school])))
    put(D / 'tags/enchantment/exclusive/ammo.json', dict(replace=False, values=ids(['silver_load', 'hollow_point'])))
    put(D / 'tags/enchantment/exclusive/fire.json', dict(replace=False, values=[NO('hearthfire'), M('fire_protection')]))
    put(D / 'tags/enchantment/exclusive/thorns.json', dict(replace=False, values=[NO('thorned_skin'), M('thorns')]))
    put(D / 'tags/enchantment/exclusive/quickdraw.json', dict(replace=False, values=[NO('quickdraw'), M('quick_charge')]))


# ================================================================ tags
TIERS = ['initiate_', '', 'ascendant_', 'exalted_', 'eternal_']
SETS = ['vesper', 'strigoi', 'lilin', 'draugr', 'frost', 'moonhowl', 'bloodmaw', 'thornhide', 'dawn', 'gunwarden', 'arcanum', 'nightblade', 'bjorn']
GUNS = ['repeating_crossbow', 'double_barrel', 'dragonmouth', 'flintlock_pistol', 'pepperbox_revolver', 'ember_pistol', 'eclipse_handcannon']
BOWS = ['yew_longbow', 'bone_recurve', 'gehenite_warbow', 'starfall_bow']
CROSSBOWS = ['hunters_crossbow', 'gehenite_arbalest']
SCYTHES = ['reaper_scythe', 'sanguine_scythe', 'gehenite_reaper', 'last_night', 'crimson_scythe', 'grave_greatsword', 'moonclaw']
SHIELDS = ['vesper_aegis', 'wolfhide_buckler', 'dawn_pavise', 'gehenite_bulwark', 'eclipse_ward']

UNDEAD = ['ash_revenant', 'bloated_corpse', 'bone_chorister', 'crypt_arbalist', 'crypt_archer', 'drowned_sailor', 'echo_wretch', 'frost_wight', 'frozen_knight',
          'ghoul', 'ice_ghoul', 'ivory_ghoul', 'grave_champion', 'grave_herald', 'grave_knight', 'ossuary_brute', 'plague_zombie', 'swamp_ghoul', 'wailing_spirit',
          'salt_husk', 'rime_wraith', 'glass_wraith']
VAMPIRES = ['feral_vampire', 'vampire_bat', 'vampire_matriarch', 'vesper_folk', 'rose_widow', 'countess_maren', 'vharn', 'blood_leech']
WEREWOLVES = ['wild_werewolf', 'young_werewolf', 'scarred_werewolf', 'packlord_werewolf', 'feral_brute', 'feral_scout', 'hrodulf', 'fenrath', 'winter_hound', 'briar_hound']
HUNTERS = ['zealot_hunter', 'zealot_marksman', 'zealot_pyrebearer', 'dawn_folk', 'grandmaster_aldric', 'kael', 'pyre_archer']
BOSSES = ['vharn', 'nyx', 'hollow_seraph', 'countess_maren', 'hrodulf', 'grandmaster_aldric', 'gorged_one', 'fenrath', 'kael']


def merge_tag(path, values, optional=False):
    """Append to a tag file without losing what other generators put there."""
    v = read_json(path, dict(replace=False, values=[]))
    existing = [x if isinstance(x, str) else x['id'] for x in v['values']]
    for x in values:
        if x not in existing:
            v['values'].append(dict(id=x, required=False) if optional else x)
    put(path, v)


def tags():
    armor = {k: [] for k in ('head_armor', 'chest_armor', 'leg_armor', 'foot_armor')}
    swords, durability = [], []
    for s in SETS:
        for t in TIERS:
            name = t + s
            armor['head_armor'].append(NO(name + '_helmet'))
            armor['chest_armor'].append(NO(name + '_chestplate'))
            armor['leg_armor'].append(NO(name + '_leggings'))
            armor['foot_armor'].append(NO(name + '_boots'))
            swords.append(NO(name + '_blade'))
    swords += [NO('silver_brand')] + [NO(i) for i in SCYTHES]
    for k, v in armor.items():
        merge_tag(V / 'tags/item' / (k + '.json'), v)
        durability += v
    merge_tag(V / 'tags/item/swords.json', swords)
    for k in ('sword', 'weapon', 'sharp_weapon', 'melee_weapon', 'fire_aspect'):
        merge_tag(V / 'tags/item/enchantable' / (k + '.json'), swords)
    merge_tag(V / 'tags/item/enchantable/durability.json', durability + swords + [NO(i) for i in GUNS + SHIELDS])
    merge_tag(V / 'tags/item/enchantable/bow.json', [NO(i) for i in BOWS])
    merge_tag(V / 'tags/item/enchantable/crossbow.json', [NO(i) for i in CROSSBOWS])
    put(D / 'tags/item/enchantable/gun.json', dict(replace=False, values=[NO(i) for i in GUNS]))
    put(D / 'tags/item/enchantable/ranged.json', dict(replace=False, values=['#minecraft:enchantable/bow', '#minecraft:enchantable/crossbow', '#noctis:enchantable/gun']))
    put(D / 'tags/item/enchantable/gun_or_crossbow.json', dict(replace=False, values=['#minecraft:enchantable/crossbow', '#noctis:enchantable/gun']))
    # accessories, runes, brews, stations
    put(D / 'tags/item/runes.json', dict(replace=False, values=[NO('rune_' + r['id']) for r in RUNES]))
    put(D / 'tags/item/clan_runes.json', dict(replace=False, values=[NO('rune_' + r['id']) for r in RUNES if r['kind'] == 'clan']))
    cat = {}
    for a in ACC:
        cat.setdefault(a['cat'].lower(), []).append(NO(a['id']))
    old = {'amulet': ['fang_pendant', 'pelt_totem', 'grave_charm', 'ghostlight_locket', 'rimeheart_amulet', 'bone_ward', 'ember_heart', 'blood_moon_pendant', 'wolfking_torc', 'inquisitor_rosary'],
           'ring': ['zealots_seal'], 'relic': ['seraph_feather']}
    for k, v in old.items():
        cat.setdefault(k, [])
        cat[k] = [NO(i) for i in v] + cat[k]
    for k, v in cat.items():
        put(D / 'tags/item/accessory' / (k + '.json'), dict(replace=False, values=v))
    put(D / 'tags/item/accessory.json', dict(replace=False, values=['#noctis:accessory/' + k for k in cat]))
    put(D / 'tags/item/cures.json', dict(replace=False, values=[NO(i) for i in ('antivenom_vial', 'rosewater_vial', 'feverfew_tincture')]))
    put(D / 'tags/item/elder_brews.json', dict(replace=False, values=[NO(i) for i in ('royal_vintage', 'elder_draught', 'eternal_decoction')]))
    put(D / 'tags/item/garlic_wards.json', dict(replace=False, values=[NO(i) for i in ('garlic', 'garlic_braid', 'garlic_charm', 'garlic_flask', 'garlic_decoction')]))
    put(D / 'tags/item/silver.json', dict(replace=False, values=[NO(i) for i in ('silver_ingot', 'silver_nugget', 'silver_shot', 'silver_brand')]))
    put(D / 'tags/item/alchemy_ingredients.json', dict(replace=False, values=[NO(i) for i in ('garlic', 'wolfsbane', 'nightshade', 'mandrake', 'moonpetal')]))
    put(D / 'tags/item/blood_vessels.json', dict(replace=False, values=[NO('blood_vial'), NO('ichor'), NO('hemolite')]))
    put(D / 'tags/item/guns.json', dict(replace=False, values=[NO(i) for i in GUNS]))
    # the villager seeds: villagers may plant the Noctis crops
    merge_tag(V / 'tags/item/villager_plantable_seeds.json', [NO(i) for i in ('wolfsbane_seeds', 'nightshade_seeds', 'mandrake_seeds', 'moonpetal_seeds')])
    # block tags
    put(D / 'tags/block/blood_stations.json', dict(replace=False, values=[NO(i) for i in ('runeforge', 'sanguine_anvil', 'blood_cauldron', 'blood_basin')]))
    # entity tags
    merge_tag(V / 'tags/entity_type/undead.json', [NO(i) for i in UNDEAD], optional=True)
    merge_tag(V / 'tags/entity_type/sensitive_to_smite.json', [NO(i) for i in UNDEAD], optional=True)
    for name, ids in (('vampires', VAMPIRES), ('werewolves', WEREWOLVES), ('hunters', HUNTERS), ('bosses', BOSSES), ('undead_court', UNDEAD)):
        put(D / 'tags/entity_type' / (name + '.json'), dict(replace=False, values=[dict(id=NO(i), required=False) for i in ids]))


# ================================================================ loot injection
# Dimension tiers of the dungeons (tools/dungeons.py reg(): overworld, nether, end, gehena).
DUNGEONS = {
    1: ['sunken_catacombs', 'black_cathedral', 'witchfinder_spire', 'plague_asylum', 'crimson_castle', 'drowned_abbey', 'gallows_fort', 'bone_colosseum', 'silver_mine', 'werewolf_den'],
    2: ['blood_citadel', 'bone_basilica', 'cinder_forge', 'basalt_prison'],
    3: ['void_cathedral', 'astral_observatory', 'end_ossuary'],
    4: ['flesh_labyrinth', 'ivory_colossus', 'glacial_catacombs'],
}
Q = {'cracked': 3, 'plain': 0, 'flawless': 1, 'radiant': 2}


def rune_entry(r, quality, weight):
    e = dict(type='minecraft:item', name=NO('rune_' + r), weight=weight)
    if quality != 'plain':
        e['functions'] = [dict(function='minecraft:set_components', components={
            'noctis:rune_quality': Q[quality], 'minecraft:custom_model_data': dict(strings=[quality])})]
    return e


def book_entry(options, weight, levels=None):
    return dict(type='minecraft:item', name='minecraft:enchanted_book', weight=weight, functions=[
        dict(function='minecraft:enchant_randomly', options=options, only_compatible=False)])


def table(name, pools):
    put(D / 'loot_table/injects' / (name + '.json'), dict(type='minecraft:chest', pools=pools, random_sequence='noctis:injects/' + name))


def pool(entries, rolls=1, empty=0):
    if empty:
        entries = entries + [dict(type='minecraft:empty', weight=empty)]
    return dict(rolls=rolls, bonus_rolls=0.0, entries=entries)


def item_e(id, weight, count=None, **kw):
    e = dict(type='minecraft:item', name=id if ':' in id else NO(id), weight=weight)
    if count:
        e['functions'] = [dict(function='minecraft:set_count', count=dict(type='minecraft:uniform', min=count[0], max=count[1]))]
    return e


COMMON_RUNES = [r['id'] for r in RUNES if r['kind'] == 'd']
CLAN_RUNES = [r['id'] for r in RUNES if r['kind'] == 'clan']


def acc_by_level(lo, hi, any_pact=True):
    return [a['id'] for a in ACC if lo <= a['level'] <= hi and (not any_pact or a['pact'] == 0 or True)]


def loot():
    """Four tables per tier: overworld, nether, end, Gehena. Each is added to the dungeon chests of its
    dimension (rich and vault tiers) and to the matching vanilla chests, so runes, books and
    accessories are found, not only crafted."""
    tiers = {
        1: dict(runes=[('cracked', 6), ('plain', 3)], acc=(8, 8), books='#noctis:in_dungeon_loot', vanilla=[
            'abandoned_mineshaft', 'desert_pyramid', 'jungle_temple', 'simple_dungeon', 'stronghold_corridor', 'stronghold_library', 'woodland_mansion', 'buried_treasure', 'shipwreck_treasure',
            'underwater_ruin_big', 'pillager_outpost', 'ancient_city', 'trial_chambers/reward']),
        2: dict(runes=[('plain', 6), ('flawless', 3)], acc=(18, 28), books='#noctis:in_dungeon_loot', vanilla=[
            'bastion_treasure', 'bastion_other', 'bastion_bridge', 'bastion_hoglin_stable', 'nether_bridge', 'ruined_portal']),
        3: dict(runes=[('flawless', 6), ('radiant', 1)], acc=(40, 50), books='#noctis:in_dungeon_loot', vanilla=['end_city_treasure', 'stronghold_crossing']),
        4: dict(runes=[('flawless', 4), ('radiant', 3)], acc=(55, 70), books='#noctis:in_dungeon_loot', vanilla=[]),
    }
    gehena_tables = ['thorn_court', 'ivory_keep', 'cinder_palace', 'ashen_warren', 'penitent_monastery', 'sunken_cathedral', 'seraph_gate']
    mods = []
    for tier, t in tiers.items():
        rune_e = []
        for q, w in t['runes']:
            for r in COMMON_RUNES:
                rune_e.append(rune_entry(r, q, w))
            if tier >= 2:
                for r in CLAN_RUNES:
                    rune_e.append(rune_entry(r, q, max(1, w // 2)))
        accs = [a for a in ACC if t['acc'][0] <= a['level'] <= t['acc'][1]]
        acc_e = [item_e(a['id'], 4 if a['level'] < 50 else 2) for a in accs]
        name = f'tier{tier}'
        table(name + '_rich', [
            pool(rune_e, rolls=dict(type='minecraft:uniform', min=0, max=2), empty=0),
            pool([book_entry(t['books'], 3)], rolls=1, empty=7),
            pool(acc_e, rolls=1, empty=14),
            pool([item_e('blank_rune', 6, (1, 3)), item_e('antivenom_vial', 2), item_e('rosewater_vial', 2), item_e('feverfew_tincture', 2), item_e('blood_vial', 4, (1, 3))], rolls=1, empty=10)])
        table(name + '_vault', [
            pool(rune_e, rolls=dict(type='minecraft:uniform', min=1, max=3)),
            pool([book_entry(t['books'], 3)], rolls=dict(type='minecraft:uniform', min=1, max=2)),
            pool(acc_e, rolls=1, empty=3),
            pool([item_e('ichor', 3, (1, 3)), item_e('alchemist_satchel', 1), item_e('eclipse_shard', 1 if tier < 3 else 3)], rolls=1, empty=4)])
        # vanilla chests: lighter, rune and book only
        table(name + '_vanilla', [
            pool(rune_e, rolls=1, empty=len(rune_e) * 4),
            pool([book_entry(t['books'], 1)], rolls=1, empty=12),
            pool(acc_e, rolls=1, empty=len(acc_e) * 6)])
        dun = DUNGEONS[tier]
        mods.append((f'{name}_rich', f'noctis:injects/{name}_rich', [f'noctis:chests/dungeons/{d}_rich' for d in dun]))
        mods.append((f'{name}_vault', f'noctis:injects/{name}_vault', [f'noctis:chests/dungeons/{d}_vault' for d in dun]))
        ids = [f'minecraft:chests/{v}' for v in t['vanilla']]
        if tier == 4:
            ids = [f'noctis:chests/{g}' for g in gehena_tables]
        if tier == 3:
            ids += ['noctis:chests/void_observatory', 'noctis:chests/nyx_sanctum']
        if ids:
            mods.append((f'{name}_vanilla', f'noctis:injects/{name}_vanilla', ids))
    names = []
    for name, tbl, ids in mods:
        put(D / 'loot_modifiers' / (name + '.json'), dict(
            type='neoforge:add_table', table=tbl,
            conditions=[dict(condition='minecraft:any_of', terms=[dict(condition='neoforge:loot_table_id', loot_table_id=i) for i in ids])]))
        names.append('noctis:' + name)
    # global list: keep the entries that other generators wrote
    p = RES / 'data/neoforge/loot_modifiers/global_loot_modifiers.json'
    v = read_json(p, dict(replace=False, entries=[]))
    v['entries'] = list(dict.fromkeys(v['entries'] + names))
    put(p, v)
    # monster drops: Gravebound is code, but the blank rune and cures also drop from the Noctis fiends' chests.


# ================================================================ villager trades
def trade(prof, level, name, wants, gives, uses=12, xp=5, extra=None, modifiers=None, discount=.05, desc=None):
    body = dict(wants=wants, gives=gives, max_uses=uses, xp=xp, reputation_discount=discount)
    if extra:
        body['additional_wants'] = extra
    if modifiers:
        body['given_item_modifiers'] = modifiers
    sub = f'{prof}/{level}' if level else prof
    put(D / 'villager_trade' / sub / (name + '.json'), body)
    return f'noctis:{sub}/{name}'


def stack(id, count=1):
    s = dict(id=id if ':' in id else NO(id))
    if count != 1:
        s['count'] = count
    return s


def add_to_tag(tag, ids):
    merge_tag(V / 'tags/villager_trade' / (tag + '.json'), ids)


def trades():
    reg = {}
    def r(prof, level, tid):
        reg.setdefault(f'{prof}/level_{level}', []).append(tid)
    # farmer: sells the garden of the night, buys what grows in it
    r('farmer', 2, trade('farmer', 2, 'garlic_emerald', stack('garlic', 20), stack('minecraft:emerald'), uses=16, xp=2))
    r('farmer', 3, trade('farmer', 3, 'emerald_wolfsbane_seeds', stack('minecraft:emerald', 2), stack('wolfsbane_seeds', 3), uses=12, xp=5))
    r('farmer', 4, trade('farmer', 4, 'nightshade_emerald', stack('nightshade', 12), stack('minecraft:emerald'), uses=16, xp=10))
    r('farmer', 5, trade('farmer', 5, 'emerald_mandrake_seeds', stack('minecraft:emerald', 5), stack('mandrake_seeds', 2), uses=8, xp=15))
    # cleric: cures and blank runes; a cleric will not sell an oath
    r('cleric', 2, trade('cleric', 2, 'emerald_rosewater', stack('minecraft:emerald', 3), stack('rosewater_vial'), uses=8, xp=5))
    r('cleric', 2, trade('cleric', 2, 'emerald_blank_rune', stack('minecraft:emerald', 4), stack('blank_rune', 2), uses=10, xp=5))
    r('cleric', 3, trade('cleric', 3, 'emerald_antivenom', stack('minecraft:emerald', 5), stack('antivenom_vial'), uses=8, xp=10))
    r('cleric', 3, trade('cleric', 3, 'emerald_rune_aegis', stack('minecraft:emerald', 8), stack('rune_aegis'), uses=6, xp=10))
    r('cleric', 4, trade('cleric', 4, 'emerald_feverfew', stack('minecraft:emerald', 6), stack('feverfew_tincture'), uses=8, xp=15))
    r('cleric', 4, trade('cleric', 4, 'emerald_rune_vitae', stack('minecraft:emerald', 12), stack('rune_vitae'), uses=4, xp=15))
    r('cleric', 5, trade('cleric', 5, 'emerald_garlic_charm', stack('minecraft:emerald', 14), stack('garlic_charm'), uses=3, xp=30))
    # weaponsmith: silver, and one blade for the hunters
    r('weaponsmith', 2, trade('weaponsmith', 2, 'emerald_silver_shot', stack('minecraft:emerald', 6), stack('silver_shot', 8), uses=12, xp=5))
    r('weaponsmith', 3, trade('weaponsmith', 3, 'silver_ingot_emerald', stack('silver_ingot', 4), stack('minecraft:emerald'), uses=16, xp=10))
    r('weaponsmith', 5, trade('weaponsmith', 5, 'emerald_enchanted_silver_brand', stack('minecraft:emerald', 24), stack('silver_brand'), uses=2, xp=30, modifiers=[
        dict(function='minecraft:set_enchantments', enchantments={'noctis:silver_bane': 2})]))
    # armorer: the armour of the night takes Veil and Garlic Ward from a book at the librarian; the armorer sells a Beast Hide shirt
    r('leatherworker', 4, trade('leatherworker', 4, 'emerald_beast_hide_jerkin', stack('minecraft:emerald', 14), stack('minecraft:leather_chestplate'), uses=3, xp=15, modifiers=[
        dict(function='minecraft:set_enchantments', enchantments={'noctis:beast_hide': 2})]))
    # librarian: books of the night, at the two levels where a librarian already sells rare books
    book = dict(function='minecraft:enchant_randomly', options='#noctis:tradeable', only_compatible=False, include_additional_cost_component=True)
    filt = dict(function='minecraft:filtered', item_filter=dict(items='minecraft:enchanted_book', predicates={'minecraft:stored_enchantments': [{}]}), on_fail=dict(function='minecraft:discard'))
    for lvl in (3, 5):
        r('librarian', lvl, trade('librarian', lvl, 'emerald_and_book_noctis_book', stack('minecraft:emerald', 10 if lvl == 3 else 20), stack('minecraft:enchanted_book'), uses=3, xp=10 * (lvl // 2),
                                  extra=stack('minecraft:book'), modifiers=[book, filt], discount=.2))
    # cartographer: a map to a dungeon of the overworld
    maps = [dict(function='minecraft:exploration_map', decoration='minecraft:target_x', destination='noctis:on_dungeon_maps', search_radius=100, skip_existing_chunks=True),
            dict(function='minecraft:set_name', name=dict(translate='filled_map.noctis_dungeon'), target='item_name'),
            dict(function='minecraft:filtered', item_filter=dict(items='minecraft:filled_map', predicates={'minecraft:map_id': {}}), on_fail=dict(function='minecraft:discard'))]
    r('cartographer', 3, trade('cartographer', 3, 'emerald_and_compass_dungeon_map', stack('minecraft:emerald', 13), stack('minecraft:map'), uses=8, xp=10, extra=stack('minecraft:compass'), modifiers=maps, discount=.2))
    put(D / 'tags/worldgen/structure/on_dungeon_maps.json', dict(replace=False, values=[NO(i) for i in DUNGEONS[1]]))
    lang('filled_map.noctis_dungeon', 'Night Dungeon Map', 'Mapa de Masmorra Noturna')
    for key, ids in reg.items():
        add_to_tag(key, ids)
    # the wandering trader
    w = {}
    w['common'] = [trade('wandering_trader', 0, 'emerald_moonpetal_seeds', stack('minecraft:emerald', 4), stack('moonpetal_seeds', 2), uses=6, xp=1),
                   trade('wandering_trader', 0, 'emerald_blank_rune', stack('minecraft:emerald', 5), stack('blank_rune'), uses=6, xp=1)]
    w['uncommon'] = [trade('wandering_trader', 0, 'emerald_alchemist_satchel', stack('minecraft:emerald', 16), stack('alchemist_satchel'), uses=1, xp=1),
                     trade('wandering_trader', 0, 'emerald_rune_stag', stack('minecraft:emerald', 10), stack('rune_stag'), uses=2, xp=1),
                     trade('wandering_trader', 0, 'emerald_rune_feather', stack('minecraft:emerald', 10), stack('rune_feather'), uses=2, xp=1)]
    for k, ids in w.items():
        add_to_tag('wandering_trader/' + k, ids)


# ================================================================ advancements
def adv(id, parent, icon, title, desc, pt_title, pt_desc, frame='task', criteria=None, hidden=False):
    crit = criteria or dict(done=dict(trigger='minecraft:impossible'))
    body = dict(parent=parent, criteria=crit, requirements=[list(crit)],
                display=dict(icon=dict(id=icon if ':' in icon else NO(icon)), title=dict(translate=f'advancement.noctis.{id}.title'),
                             description=dict(translate=f'advancement.noctis.{id}.description'), frame=frame, show_toast=True, announce_to_chat=frame != 'task', hidden=hidden))
    if parent is None:
        del body['parent']
    put(D / 'advancement' / (id + '.json'), body)
    lang(f'advancement.noctis.{id}.title', title, pt_title)
    lang(f'advancement.noctis.{id}.description', desc, pt_desc)


def has(*items):
    return dict(has=dict(trigger='minecraft:inventory_changed', conditions=dict(items=[dict(items=[NO(i) for i in items])])))


def kill(*entities):
    return dict(slain=dict(trigger='minecraft:player_killed_entity', conditions=dict(entity=[dict(condition='minecraft:entity_properties', entity='this', predicate=dict(type=[NO(e) for e in entities]))])))


ROAD = [
    (8, 'vampire_fang', 'First Trial', 'Reach Blood Level 8 and answer the first Trial', 'Primeira Provação', 'Alcance o Nível de Sangue 8 e responda à primeira Provação', 'task'),
    (18, 'elder_heart', 'The Elder Falls', 'Reach Blood Level 18, the measure of an Elder', 'O Ancião Cai', 'Alcance o Nível de Sangue 18, a medida de um Ancião', 'task'),
    (28, 'ichor', 'Third Stage', 'Reach Blood Level 28 and face the Sovereigns', 'Terceiro Estágio', 'Alcance o Nível de Sangue 28 e enfrente os Soberanos', 'goal'),
    (40, 'eclipse_shard', "Vharn's Shadow", 'Reach Blood Level 40 and the doors of the Citadel', 'A Sombra de Vharn', 'Alcance o Nível de Sangue 40 e as portas da Cidadela', 'goal'),
    (50, 'primordial_core', 'Nyx Rises', 'Reach Blood Level 50 and the Sanctum of the Void', 'Nyx Desperta', 'Alcance o Nível de Sangue 50 e o Santuário do Vazio', 'goal'),
    (55, 'gehenite_ingot', 'The Gate Opens', 'Reach Blood Level 55, the key to Gehena', 'O Portão se Abre', 'Alcance o Nível de Sangue 55, a chave de Gehena', 'goal'),
    (70, 'royal_garnet', "The Kings' Reach", 'Reach Blood Level 70 and the thrones of Gehena', 'O Alcance dos Reis', 'Alcance o Nível de Sangue 70 e os tronos de Gehena', 'challenge'),
    (90, 'seraph_feather', "Seraph's Light", 'Reach Blood Level 90 and the last of the angels', 'A Luz do Serafim', 'Alcance o Nível de Sangue 90 e o último dos anjos', 'challenge'),
    (100, 'primordial_core', 'Perfected Night', 'Reach Blood Level 100, the cap of the Blood Web', 'Noite Perfeita', 'Alcance o Nível de Sangue 100, o limite da Teia de Sangue', 'challenge'),
]


def advancements():
    parent = 'noctis:codex'
    for lvl, icon, t, d, pt, pd, frame in ROAD:
        id = f'road_level_{lvl}'
        adv(id, parent, icon, t, d, pt, pd, frame)
        parent = NO(id)
    # lines of the three pacts
    adv('v_signet', 'noctis:feed', 'sanguine_signet', 'Signet of the Night', 'Hold a Sanguine Signet', 'Sinete da Noite', 'Segure um Sinete Sanguíneo', criteria=has('sanguine_signet'))
    adv('set_sanguine', NO('v_signet'), 'vein_charm', 'Sanguine Regalia', 'Wear all four pieces of the Sanguine Regalia', 'Régia Sanguínea', 'Vista as quatro peças da Régia Sanguínea', 'goal')
    adv('v_vintage', NO('set_sanguine'), 'royal_vintage', 'Vintage of Kings', 'Hold a Royal Vintage', 'Safra dos Reis', 'Segure uma Safra Real', 'challenge', criteria=has('royal_vintage'))
    adv('w_band', 'noctis:form', 'howlers_band', "Howler's Band", "Hold a Howler's Band", 'Aliança do Uivador', 'Segure uma Aliança do Uivador', criteria=has('howlers_band'))
    adv('set_wildwood', NO('w_band'), 'packmate_charm', 'Wildwood Fetters', 'Wear all four pieces of the Wildwood Fetters', 'Grilhões da Floresta Selvagem', 'Vista as quatro peças dos Grilhões da Floresta Selvagem', 'goal')
    adv('w_draught', NO('set_wildwood'), 'elder_draught', "Elder's Draught", "Hold an Elder's Draught", 'Poção do Ancião', 'Segure uma Poção do Ancião', 'challenge', criteria=has('elder_draught'))
    adv('h_seal', 'noctis:bounty', 'silver_seal_ring', 'Seal of Silver', 'Hold a Silver Seal Ring', 'Selo de Prata', 'Segure um Anel de Selo de Prata', criteria=has('silver_seal_ring'))
    adv('set_warden', NO('h_seal'), 'hunters_token', 'Dawnwarden Kit', 'Wear all four pieces of the Dawnwarden Kit', 'Kit do Guardião da Aurora', 'Vista as quatro peças do Kit do Guardião da Aurora', 'goal')
    adv('h_decoction', NO('set_warden'), 'eternal_decoction', 'Eternal Decoction', 'Hold an Eternal Decoction', 'Decocção Eterna', 'Segure uma Decocção Eterna', 'challenge', criteria=has('eternal_decoction'))
    # the craft: runes, enchantments, accessories, brews
    adv('anvil', 'noctis:rune', 'sanguine_anvil', 'Blood on the Anvil', 'Enchant an item at the Sanguine Anvil', 'Sangue na Bigorna', 'Encante um item na Bigorna Sanguínea')
    adv('radiant', 'noctis:rune', 'rune_vitae', 'Radiant', 'Set a Radiant rune or merge one at the Runeforge', 'Radiante', 'Engaste uma runa Radiante ou funda uma na Forja de Runas', 'goal')
    adv('amulet', 'noctis:codex', 'fang_pendant', 'Worn Close', 'Attune an accessory', 'Junto ao Corpo', 'Sintonize um acessório')
    adv('regalia', NO('amulet'), 'eclipse_reliquary', 'Dressed for the Court', 'Wear six accessories at once', 'Vestido para a Corte', 'Use seis acessórios ao mesmo tempo', 'goal')
    adv('alchemy', 'noctis:codex', 'alchemists_bench', 'Apothecary of Night', 'Brew your first draught at an alchemy station', 'Boticário da Noite', 'Prepare sua primeira poção em uma estação de alquimia')
    adv('cure', NO('alchemy'), 'antivenom_vial', 'Counter-Poison', 'Cure an affliction with a Noctis remedy', 'Contraveneno', 'Cure uma aflição com um remédio de Noctis')
    adv('elder_brew', NO('alchemy'), 'royal_vintage', "Elder's Cellar", 'Drink an Elder brew of Gehena', 'Adega dos Anciãos', 'Beba uma poção anciã de Gehena', 'goal')
    # advancements that Java already awards and that had no file
    adv('oath', 'noctis:rite', 'pact_altar', 'The Oath', 'Swear an oath to a bloodline', 'O Juramento', 'Faça um juramento a uma linhagem', 'goal')
    adv('keystone', 'noctis:codex', 'primordial_core', 'Keystone', 'Take a keystone of the Blood Web', 'Pedra-chave', 'Obtenha uma pedra-chave da Teia de Sangue', 'goal')
    adv('gate', 'noctis:codex', 'gehenite_ingot', 'Threshold', 'Open the gate to Gehena', 'Limiar', 'Abra o portão de Gehena', 'goal')
    adv('gehena', NO('gate'), 'royal_garnet', 'Into Gehena', 'Step into Gehena', 'Em Gehena', 'Entre em Gehena', 'challenge')
    adv('contract', 'noctis:codex', 'blood_vial', 'A Fair Bargain', 'Strike a contract with a denizen', 'Um Acordo Justo', 'Feche um contrato com um habitante')


# ================================================================ lang
def write_lang():
    EN['key.noctis.accessories'] = 'Open Accessories'
    PT['key.noctis.accessories'] = 'Abrir Acessórios'
    for name, table in (('en_us', EN), ('pt_br', PT)):
        p = A / 'lang' / (name + '.json')
        d = read_json(p, {})
        d.update(table)
        p.write_text(json.dumps(d, indent=2, ensure_ascii=False, sort_keys=True) + '\n', encoding='utf8')


def main():
    accessories()
    runes()
    brews()
    effects()
    blocks()
    recipes()
    enchantments()
    tags()
    loot()
    trades()
    advancements()
    write_lang()
    print('gaps ok:', len(ACC), 'accessories,', len(RUNES) - 15, 'new runes,', len(SCHOOL), 'enchantments')


if __name__ == '__main__':
    main()
