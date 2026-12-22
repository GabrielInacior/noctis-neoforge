"""Data of the third gear round (docs/GEAR.md section 2.7): the waterskin, the Moon Farglass, seven boss trophies, two armour trim patterns with their
smithing templates.

    python tools/gear3.py            write everything (idempotent): item definitions, models, block states and models, loot, recipes, tags, trim patterns,
                                     the armor_trims atlas entry and the English and Brazilian Portuguese names
    python tools/gear3.py --list     print every registered id of this round, one per line

Source of truth for ids and numbers: the tables of src/main/java/br/noctis/GearCraft.java (read with regular expressions). Art: tools/tex_gear3.py.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
RES = ROOT / 'src/main/resources'
A = RES / 'assets/noctis'
D = RES / 'data/noctis'
JAVA = (ROOT / 'src/main/java/br/noctis/GearCraft.java').read_text(encoding='utf-8')

TROPHIES = [dict(id=a, line=b, kinds=[int(k) for k in c.split(',')]) for a, b, c in re.findall(r'new Trophy\("(\w+)", T\.n\("([^"]+)"\), "([\d,]+)"\)', JAVA)]
PATTERNS = [dict(id=a, template=b) for a, b in re.findall(r'new Pattern\("(\w+)", "(\w+)"\)', JAVA)]
SIPS = int(re.search(r'static final int SIPS = (\d+)', JAVA).group(1))

NAMES = {
    'waterskin': ('Waterskin', 'Odre'), 'moon_farglass': ('Moon Farglass', 'Luneta Lunar'),
    'crescent_armor_trim_smithing_template': ('Smithing Template', 'Molde de Ferraria'),
    'talon_armor_trim_smithing_template': ('Smithing Template', 'Molde de Ferraria'),
}
BLOCK_NAMES = {
    'trophy_wolf': ('Wolf Elder Trophy', 'Troféu do Ancião dos Lobos'), 'trophy_fang': ('Vampire Elder Trophy', 'Troféu do Ancião Vampiro'),
    'trophy_hunter': ('Hunter Elder Trophy', 'Troféu do Ancião dos Caçadores'), 'trophy_draugr': ("Steinar's Trophy", 'Troféu de Steinar'),
    'trophy_cinder': ("Cinder Tyrant's Trophy", 'Troféu do Tirano de Cinzas'), 'trophy_void': ("Shepherd's Trophy", 'Troféu do Pastor'),
    'trophy_seraph': ("Seraph's Trophy", 'Troféu do Serafim'),
}
PATTERN_NAMES = {'crescent': ('Crescent Armor Trim', 'Adorno de Armadura Crescente'), 'talon': ('Talon Armor Trim', 'Adorno de Armadura Garra')}
HELD = {'waterskin', 'moon_farglass'}


def n(i):
    return 'noctis:' + i


def put(p, v):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(v, indent=2) + '\n', encoding='utf-8')


def read(p):
    return json.loads(p.read_text(encoding='utf-8'))


def all_items():
    return ['waterskin', 'moon_farglass'] + [p['template'] for p in PATTERNS]


def all_blocks():
    return [t['id'] for t in TROPHIES]


# ---------------------------------------------------------------- trophy models
# Texture sheet of 32 x 32: A emblem (uv 0,0,8,8), B stone (8,0,16,8), C accent (0,8,8,16), D dark (8,8,16,16)
REG = {'A': [0, 0, 8, 8], 'B': [8, 0, 16, 8], 'C': [0, 8, 8, 16], 'D': [8, 8, 16, 16]}


def face(reg, w=None, h=None):
    """A face that samples a region; with a size in model pixels it samples a patch of that size (2 texels a pixel) so thin parts are not stretched."""
    x0, y0, x1, y1 = REG[reg]
    if w is not None:
        x1 = min(x1, x0 + max(1, w / 2))
        y1 = min(y1, y0 + max(1, h / 2))
    return {'uv': [x0, y0, x1, y1], 'texture': '#all'}


def box(frm, to, north='C', side='C', top='C', rot=None, tex=None):
    sx, sy, sz = (to[i] - frm[i] for i in range(3))
    f = {
        'north': face(north) if north in ('A', 'D') else face(north, sx, sy),
        'south': face('D'),
        'east': face(side, sz, sy), 'west': face(side, sz, sy),
        'up': face(top, sx, sz), 'down': face(top, sx, sz),
    }
    e = {'from': [round(v, 3) for v in frm], 'to': [round(v, 3) for v in to], 'faces': f}
    if rot:
        axis, angle, origin = rot
        e['rotation'] = {'angle': angle, 'axis': axis, 'origin': [round(v, 3) for v in origin]}
    return e


def shift(e, dx, dy, dz):
    out = json.loads(json.dumps(e))
    out['from'] = [out['from'][0] + dx, out['from'][1] + dy, out['from'][2] + dz]
    out['to'] = [out['to'][0] + dx, out['to'][1] + dy, out['to'][2] + dz]
    if 'rotation' in out:
        o = out['rotation']['origin']
        out['rotation']['origin'] = [o[0] + dx, o[1] + dy, o[2] + dz]
    return out


def plate(y0=0, size=10, emblem=True):
    return box((0, y0, 4), (size, y0 + size, 6), north='A' if emblem else 'D', side='B', top='B')


# figures in local coordinates (x 0..10, y 0..12, z 0..6; the north face is the front)
def fig_wolf():
    return [plate(0, 10), box((1, 10, 4.5), (3.5, 12, 5.5), side='C', top='C'), box((6.5, 10, 4.5), (9, 12, 5.5)), box((3.5, 1.5, 2.5), (6.5, 4.5, 4))]


def fig_fang():
    return [plate(2, 10),
            box((-2.5, 5, 4.2), (1, 12, 5.2), rot=('z', 22.5, (1, 5, 4.7))), box((9, 5, 4.2), (12.5, 12, 5.2), rot=('z', -22.5, (9, 5, 4.7))),
            box((3.6, 0, 3.2), (4.6, 2.4, 4.2)), box((5.4, 0, 3.2), (6.4, 2.4, 4.2))]


def fig_hunter():
    return [box((4.5, -2, 2.5), (5.5, 12, 3.5), rot=('z', 45, (5, 5, 3))), box((4.5, -2, 2.5), (5.5, 12, 3.5), rot=('z', -45, (5, 5, 3))), plate(0, 10)]


def fig_draugr():
    return [plate(0, 10), box((4, 3.5, 2.5), (6, 5.5, 4)), box((4.5, 10, 4.2), (5.5, 12.5, 5.2)), box((-1, 8, 4.4), (1.5, 11, 5.6)), box((8.5, 8, 4.4), (11, 11, 5.6))]


def fig_cinder():
    return [plate(0, 10), box((1.6, 0, 3), (3.4, 5.5, 4.6), rot=('z', 14, (2.5, 0, 3.8))), box((6.6, 0, 3), (8.4, 6.5, 4.6), rot=('z', -14, (7.5, 0, 3.8))),
            box((4.1, 0, 2.2), (5.9, 8.5, 3.9))]


def fig_void():
    return [box((1.2, 1.2, 4.6), (8.8, 8.8, 5.4), north='D', side='B', top='B', rot=('z', 45, (5, 5, 5))), plate(1, 8)]


def fig_seraph():
    return [plate(0, 10), box((6, 0, 2.8), (8, 12.5, 4), rot=('z', 18, (7, 0, 3.4))), box((2.2, 0, 3.2), (3.6, 9, 4.2), rot=('z', -8, (2.9, 0, 3.7)))]


FIGS = {'trophy_wolf': fig_wolf, 'trophy_fang': fig_fang, 'trophy_hunter': fig_hunter, 'trophy_draugr': fig_draugr, 'trophy_cinder': fig_cinder, 'trophy_void': fig_void,
        'trophy_seraph': fig_seraph}


def floor_model(i):
    els = [box((3, 0, 3), (13, 3, 13), north='B', side='B', top='B'), box((4, 3, 4), (12, 4, 12), north='B', side='B', top='B')]
    els += [shift(e, 3, 4, 5) for e in FIGS[i]()]
    return {'parent': 'minecraft:block/block', 'textures': {'all': f'noctis:block/{i}', 'particle': f'noctis:block/{i}'}, 'elements': els}


def wall_model(i):
    els = [box((2, 2, 12), (14, 14, 16), north='D', side='B', top='B')]
    els += [shift(e, 3, 2, 6) for e in FIGS[i]()]
    return {'parent': 'minecraft:block/block', 'textures': {'all': f'noctis:block/{i}', 'particle': f'noctis:block/{i}'}, 'elements': els}


def blocks():
    for t in TROPHIES:
        i = t['id']
        put(A / 'models/block' / f'{i}.json', floor_model(i))
        put(A / 'models/block' / f'{i}_wall.json', wall_model(i))
        variants = {}
        for f, y in (('north', 0), ('east', 90), ('south', 180), ('west', 270)):
            for wall in ('false', 'true'):
                m = {'model': f'noctis:block/{i}' + ('_wall' if wall == 'true' else '')}
                if y:
                    m['y'] = y
                variants[f'facing={f},wall={wall}'] = m
        put(A / 'blockstates' / f'{i}.json', {'variants': variants})
        put(A / 'items' / f'{i}.json', {'model': {'type': 'minecraft:model', 'model': f'noctis:block/{i}'}})
        put(D / 'loot_table/blocks' / f'{i}.json', {
            'type': 'minecraft:block', 'pools': [{'bonus_rolls': 0.0, 'rolls': 1.0, 'conditions': [{'condition': 'minecraft:survives_explosion'}],
                                                  'entries': [{'type': 'minecraft:item', 'name': n(i)}]}], 'random_sequence': f'noctis:blocks/{i}'})


# ---------------------------------------------------------------- items
def items():
    def gen(i):
        put(A / 'models/item' / f'{i}.json', {'parent': 'minecraft:item/generated', 'textures': {'layer0': f'noctis:item/{i}'}})

    for i in ('waterskin_two', 'waterskin_one', 'waterskin_empty'):
        gen(i)
    gen('waterskin')
    gen('moon_farglass')
    put(A / 'items/moon_farglass.json', {'model': {'type': 'minecraft:model', 'model': 'noctis:item/moon_farglass'}})
    # the skin shows how full it is: its damage is the swallows drunk (0 full .. SIPS empty)
    put(A / 'items/waterskin.json', {'model': {
        'type': 'minecraft:range_dispatch', 'property': 'minecraft:damage', 'normalize': False,
        'entries': [{'threshold': 1, 'model': {'type': 'minecraft:model', 'model': 'noctis:item/waterskin_two'}},
                    {'threshold': 2, 'model': {'type': 'minecraft:model', 'model': 'noctis:item/waterskin_one'}},
                    {'threshold': SIPS, 'model': {'type': 'minecraft:model', 'model': 'noctis:item/waterskin_empty'}}],
        'fallback': {'type': 'minecraft:model', 'model': 'noctis:item/waterskin'}}})
    for p in PATTERNS:
        t = p['template']
        gen(t)
        put(A / 'items' / f'{t}.json', {'model': {'type': 'minecraft:model', 'model': f'noctis:item/{t}'}})


# ---------------------------------------------------------------- trim patterns, the atlas, the smithing recipes
def trims():
    for p in PATTERNS:
        put(D / 'trim_pattern' / f"{p['id']}.json", {'asset_id': n(p['id']), 'decal': False, 'description': {'translate': f"trim_pattern.noctis.{p['id']}"}})
    # the atlas of the armour trims lists every pattern texture with the palettes of the vanilla materials (the sprite is <texture>_<material>)
    van = ['amethyst', 'copper', 'copper_darker', 'diamond', 'diamond_darker', 'emerald', 'gold', 'gold_darker', 'iron', 'iron_darker', 'lapis', 'netherite', 'netherite_darker',
           'quartz', 'redstone', 'resin']
    textures = []
    for p in PATTERNS:
        textures += [f"noctis:trims/entity/humanoid/{p['id']}", f"noctis:trims/entity/humanoid_leggings/{p['id']}"]
    put(A / 'atlases/armor_trims.json', {'sources': [{
        'type': 'minecraft:paletted_permutations', 'palette_key': 'minecraft:trims/color_palettes/trim_palette',
        'permutations': {m: f'minecraft:trims/color_palettes/{m}' for m in van}, 'textures': textures}]})
    g = D / 'recipe/gear'
    for p in PATTERNS:
        t = p['template']
        put(g / f'{t}_smithing_trim.json', {'type': 'minecraft:smithing_trim', 'addition': '#minecraft:trim_materials', 'base': '#minecraft:trimmable_armor', 'pattern': n(p['id']),
                                           'template': n(t)})


def shaped(result, pattern, key, count=1, category='equipment'):
    return {'type': 'minecraft:crafting_shaped', 'category': category, 'pattern': pattern, 'key': key, 'result': {'id': n(result), 'count': count}}


def shapeless(result, ings, count=1, category='misc'):
    return {'type': 'minecraft:crafting_shapeless', 'category': category, 'ingredients': ings, 'result': {'id': n(result), 'count': count}}


def recipes():
    g = D / 'recipe/gear'
    put(g / 'waterskin.json', shaped('waterskin', [' S ', 'LBL', ' L '], {'S': 'minecraft:string', 'L': 'minecraft:leather', 'B': 'minecraft:glass_bottle'}))
    put(g / 'moon_farglass.json', shaped('moon_farglass', ['A', 'M', 'S'], {'A': 'minecraft:amethyst_shard', 'M': n('moonsteel'), 'S': n('silver_ingot')}))
    put(g / 'crescent_armor_trim_smithing_template.json', shapeless('crescent_armor_trim_smithing_template', ['minecraft:paper', n('moonsteel'), n('silver_ingot'), 'minecraft:lapis_lazuli']))
    put(g / 'talon_armor_trim_smithing_template.json', shapeless('talon_armor_trim_smithing_template', ['minecraft:paper', n('werewolf_hide'), n('werewolf_hide'), n('fiend_chitin')]))
    # duplication, as for the vanilla templates: seven of the material, the template and a block of the right rock make two
    for t, mat, block in (('crescent_armor_trim_smithing_template', n('silver_ingot'), 'minecraft:smooth_stone'), ('talon_armor_trim_smithing_template', n('ossified_plate'), 'minecraft:bone_block')):
        put(g / f'{t}_duplicate.json', shaped(t, ['#S#', '#C#', '###'], {'#': mat, 'S': n(t), 'C': block}, 2, 'misc'))


def merge_tag(path, values):
    j = read(path) if path.exists() else {'replace': False, 'values': []}
    for v in values:
        if v not in j['values']:
            j['values'].append(v)
    put(path, j)


def tags():
    T = RES / 'data'
    merge_tag(T / 'minecraft/tags/block/mineable/pickaxe.json', [n(t['id']) for t in TROPHIES])


def lang():
    names = {}
    for i, v in NAMES.items():
        names[f'item.noctis.{i}'] = v
    for p in PATTERNS:
        names[f"item.noctis.{p['template']}.new"] = PATTERN_NAMES[p['id']]
        names[f"trim_pattern.noctis.{p['id']}"] = PATTERN_NAMES[p['id']]
    for b, v in BLOCK_NAMES.items():
        names[f'block.noctis.{b}'] = v
    for code_i, code in enumerate(('en_us', 'pt_br')):
        p = A / 'lang' / f'{code}.json'
        d = json.loads(p.read_text(encoding='utf-8'))
        for key, v in names.items():
            d[key] = v[code_i]
        out = json.dumps(dict(sorted(d.items())), indent=2, ensure_ascii=False).replace('\n', '\r\n') + '\r\n'
        with open(p, 'w', encoding='utf-8', newline='') as f:
            f.write(out)


def main():
    if '--list' in sys.argv:
        print('\n'.join(all_items() + all_blocks()))
        return
    items()
    blocks()
    trims()
    recipes()
    tags()
    lang()
    print('gear3:', len(all_items()), 'items,', len(all_blocks()), 'trophy blocks,', len(PATTERNS), 'trim patterns')


if __name__ == '__main__':
    main()
