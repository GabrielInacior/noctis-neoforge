"""Limiar blocks and materials (br.noctis.Limiar): textures, models, blockstates, loot, recipes, tags and English/Portuguese names.

    python tools/limiar_blocks.py                 write everything (idempotent)
    python tools/limiar_blocks.py --sheet         also draw docs/gallery/limiar-blocks-0.3.png and limiar-blocks-sprites-0.3.png

The block list, the stone/wood/plant families and the contract of ids come from src/main/java/br/noctis/Limiar.java. Opaque faces are
drawn by tools/finish_limiar.py (the clean method of the final block pass), faces with transparency and the three item icons by
tools/limiar_sprites.py. Walls, doors, fences, gates, trapdoors, buttons, plates and glass panes copy the vanilla models and are
re-skinned, so they behave and look like the vanilla pieces. Tags put the stone, wood, soil and sand into the vanilla families, so
stone tools, furnaces, sticks, chests and glass work with what the Limiar offers. Needs the merged Minecraft jar in build/moddev.
"""
import io
import json
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import flora as F  # noqa: E402  (helpers: models, states, loot, tags, texture writer)
import finish_limiar as FL  # noqa: E402
import limiar_sprites as SP  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
A, D = F.A, F.D
JAVA = (ROOT / 'src/main/java/br/noctis/Limiar.java').read_text(encoding='utf8')
JAR = next((ROOT / 'build/moddev/artifacts').glob('minecraft-patched-*-merged.jar'))
Z = zipfile.ZipFile(JAR)
no, mc = F.no, F.mc
W = 'ghostwood'

STONE_SHAPES = {'cobbled_gloamstone': ['stairs', 'slab', 'wall'], 'polished_gloamstone': ['stairs', 'slab'], 'gloamstone_bricks': ['stairs', 'slab', 'wall']}
PIECES = ['fence', 'fence_gate', 'door', 'trapdoor', 'button', 'pressure_plate']
NAMES = {
    'twilight_sod': ('Twilight Sod', 'Gramado Crepuscular'), 'silver_turf': ('Silver Turf', 'Relva Prateada'), 'heather_turf': ('Heather Turf', 'Relva de Urze'),
    'silverwood_duff': ('Silverwood Duff', 'Serrapilheira Prateada'), 'gloam_peat': ('Gloam Peat', 'Turfa Sombria'), 'gloam_loam': ('Gloam Loam', 'Marga Sombria'), 'pale_gravel': ('Pale Gravel', 'Cascalho Pálido'),
    'mirror_sand': ('Mirror Sand', 'Areia-Espelho'), 'gloamstone': ('Gloamstone', 'Pedra Sombria'), 'cobbled_gloamstone': ('Cobbled Gloamstone', 'Pedra Sombria Bruta'),
    'polished_gloamstone': ('Polished Gloamstone', 'Pedra Sombria Polida'), 'gloamstone_bricks': ('Gloamstone Bricks', 'Tijolos de Pedra Sombria'),
    'chiseled_gloamstone': ('Chiseled Gloamstone', 'Pedra Sombria Entalhada'), 'ghostwood_log': ('Ghostwood Log', 'Tronco de Madeira-Fantasma'),
    'stripped_ghostwood_log': ('Stripped Ghostwood Log', 'Tronco de Madeira-Fantasma Descascado'), 'ghostwood_planks': ('Ghostwood Planks', 'Tábuas de Madeira-Fantasma'),
    'ghostwood_stairs': ('Ghostwood Stairs', 'Escadas de Madeira-Fantasma'), 'ghostwood_slab': ('Ghostwood Slab', 'Laje de Madeira-Fantasma'),
    'ghostwood_fence': ('Ghostwood Fence', 'Cerca de Madeira-Fantasma'), 'ghostwood_fence_gate': ('Ghostwood Fence Gate', 'Portão de Madeira-Fantasma'),
    'ghostwood_door': ('Ghostwood Door', 'Porta de Madeira-Fantasma'), 'ghostwood_trapdoor': ('Ghostwood Trapdoor', 'Alçapão de Madeira-Fantasma'),
    'ghostwood_button': ('Ghostwood Button', 'Botão de Madeira-Fantasma'), 'ghostwood_pressure_plate': ('Ghostwood Pressure Plate', 'Placa de Pressão de Madeira-Fantasma'),
    'ghostwood_leaves': ('Ghostwood Leaves', 'Folhas de Madeira-Fantasma'), 'ghostwood_sapling': ('Ghostwood Sapling', 'Muda de Madeira-Fantasma'),
    'silverbloom': ('Silverbloom', 'Flor-de-Prata'), 'wisp_reed': ('Wisp Reed', 'Junco-Fátuo'), 'spirit_lantern': ('Spirit Lantern', 'Lanterna-Espírito'),
    'glow_caps': ('Glow Caps', 'Chapéus Luminosos'), 'mist_moss': ('Mist Moss', 'Musgo de Névoa'), 'mirror_glass': ('Mirror Glass', 'Vidro-Espelho'),
    'mirror_glass_pane': ('Mirror Glass Pane', 'Vidraça-Espelho'), 'mirror_monolith': ('Mirror Monolith', 'Monólito-Espelho'), 'spirit_lamp': ('Spirit Lamp', 'Lâmpada-Espírito'),
    'spirit_quartz_ore': ('Spirit Quartz Ore', 'Minério de Quartzo-Espírito'), 'mirror_silver_ore': ('Mirror Silver Ore', 'Minério de Prata-Espelho'),
    'spirit_quartz': ('Spirit Quartz', 'Quartzo-Espírito'), 'mirror_silver': ('Mirror Silver', 'Prata-Espelho'), 'spirit_pearl': ('Spirit Pearl', 'Pérola-Espírito'),
}
for base, shapes in STONE_SHAPES.items():
    en, pt = NAMES[base]
    for s in shapes:
        k = base + '_' + s
        NAMES[k] = (f"{en.replace('Bricks', 'Brick')} {s.capitalize()}",
                    {'stairs': 'Escadas de ', 'slab': 'Laje de ', 'wall': 'Muro de '}[s] + pt.replace('Pedra Sombria Bruta', 'Pedra Sombria Bruta').replace('Tijolos de ', 'Tijolos de '))
BLOCKS = []     # every block with an item, creative order
RECIPES = {}


def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n', encoding='utf8')


def tex(name, im, emit=None, kind='block', smooth=None, f0=10):
    F.save_tex(name, im, emit, kind=kind, smooth=smooth, f0=f0)


def face(name):
    """An opaque face from finish_limiar: (RGBA image, emit as (x, y, strength))."""
    r = FL.SPECS[name]()
    img, emit = r if isinstance(r, tuple) else (r, [])
    emit = emit or []
    return Image.fromarray(np.asarray(img, np.uint8)).convert('RGBA'), [(x, y, e) for x, y, _, e in emit]


def reg_name(id, kind='block'):
    en, pt = NAMES.get(id, (F.title(id), F.title(id)))
    F.LANG[f'{kind}.noctis.{id}'] = en
    PT[f'{kind}.noctis.{id}'] = pt


PT = {}


def recipe(file, data):
    RECIPES[file] = data


def shaped(file, pattern, key, result, count=1, category='building', group=None):
    d = {'type': 'minecraft:crafting_shaped', 'category': category, 'key': {k: (v if ':' in v or v.startswith('#') else no(v)) for k, v in key.items()},
         'pattern': pattern, 'result': {'id': no(result), 'count': count}}
    if group:
        d['group'] = group
    recipe(file, d)


def shapeless(file, ingredients, result, count=1, category='building', group=None):
    d = {'type': 'minecraft:crafting_shapeless', 'category': category, 'ingredients': [i if (':' in i or i.startswith('#')) else no(i) for i in ingredients],
         'result': {'id': no(result), 'count': count}}
    if group:
        d['group'] = group
    recipe(file, d)


def cutting(src, result, count=1):
    recipe(f'{result}_from_{src}_stonecutting', {'type': 'minecraft:stonecutting', 'ingredient': no(src), 'result': {'id': no(result), 'count': count}})


# ------------------------------------------------------------------------------------------------------------------ vanilla copies
def vanilla(path):
    return json.loads(Z.read(path).decode())


def rename(obj, old, new):
    text = json.dumps(obj)
    text = text.replace('minecraft:block/' + old, 'noctis:block/' + new).replace('minecraft:item/' + old, 'noctis:item/' + new)
    text = text.replace('"minecraft:' + old, '"noctis:' + new)
    return json.loads(text)


def copy_family(old_prefix, new_prefix, piece, texture_map):
    """Blockstate, every model it names, item definition and loot of a vanilla block, renamed and re-skinned."""
    old, new = old_prefix + piece, new_prefix + piece
    state = rename(vanilla(f'assets/minecraft/blockstates/{old}.json'), old_prefix, new_prefix)
    put(A / f'blockstates/{new}.json', state)
    models = set(re.findall(r'noctis:block/(' + re.escape(new_prefix) + r'[a-z_]*)', json.dumps(state)))
    item = vanilla(f'assets/minecraft/items/{old}.json')
    models |= {m.replace(old_prefix, new_prefix, 1) for m in re.findall(r'minecraft:block/(' + re.escape(old_prefix) + r'[a-z_]*)', json.dumps(item))}
    for m in sorted(models):
        src = m.replace(new_prefix, old_prefix, 1)
        text = json.dumps(vanilla(f'assets/minecraft/models/block/{src}.json'))
        for a, b in texture_map.items():
            text = text.replace(a, b)
        put(A / f'models/block/{m}.json', json.loads(text))
    item = rename(item, old_prefix, new_prefix)
    put(A / f'items/{new}.json', item)
    for item_model in set(re.findall(r'noctis:item/([a-z_]+)', json.dumps(item))):
        put(A / f'models/item/{item_model}.json', {'parent': 'minecraft:item/generated', 'textures': {'layer0': 'noctis:item/' + item_model}})
    loot = rename(vanilla(f'data/minecraft/loot_table/blocks/{old}.json'), old_prefix, new_prefix)
    loot['random_sequence'] = 'noctis:blocks/' + new
    put(D / f'loot_table/blocks/{new}.json', loot)


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3]) + (c[3],)


def door_textures(planks):
    """Vertical boards from the planks, a darker frame, a window of four panes up top and a latch on the lower half."""
    p = planks.transpose(Image.Transpose.ROTATE_90)
    top, bottom = p.copy(), p.copy()
    for im, window in ((top, True), (bottom, False)):
        px = im.load()
        for i in range(16):
            for (x, y) in ((0, i), (15, i)):
                px[x, y] = shade(px[x, y], .62)
            if window and i == 0:
                px[i, 0] = shade(px[i, 0], .62)
            if not window and i == 15:
                px[i, 15] = shade(px[i, 15], .62)
        if window:
            for x in range(3, 13):
                for y in range(3, 10):
                    if x in (3, 12) or y in (3, 9) or x in (7, 8) or y == 6:
                        px[x, y] = shade(px[x, y], .55)
                    else:
                        px[x, y] = (150, 196, 200, 120) if (x + y) % 7 else (210, 232, 236, 150)
        else:
            for x in range(3, 13):
                for y in range(3, 13):
                    if x in (3, 12) or y in (3, 12):
                        px[x, y] = shade(px[x, y], .7)
            px[12, 1], px[12, 2], px[13, 1] = (60, 70, 92, 255), (150, 160, 184, 255), (60, 70, 92, 255)
    trap = planks.transpose(Image.Transpose.ROTATE_90)
    px = trap.load()
    for i in range(16):
        for (x, y) in ((0, i), (15, i), (i, 0), (i, 15)):
            px[x, y] = shade(px[x, y], .6)
    for (x0, y0) in ((3, 3), (9, 3), (3, 9), (9, 9)):
        for x in range(x0, x0 + 4):
            for y in range(y0, y0 + 4):
                px[x, y] = (0, 0, 0, 0)
    icon = Image.new('RGBA', (16, 16))
    tall = Image.new('RGBA', (16, 32))
    tall.paste(top, (0, 0))
    tall.paste(bottom, (0, 16))
    small = tall.resize((8, 16), Image.NEAREST)
    icon.paste(small, (4, 0))
    ipx = icon.load()
    for y in range(16):
        if ipx[4, y][3]:
            ipx[4, y] = shade(ipx[4, y], .6)
        if ipx[11, y][3]:
            ipx[11, y] = shade(ipx[11, y], .6)
    return top, bottom, trap, icon


# ------------------------------------------------------------------------------------------------------------------ builders
def block_cube(id, parent_all=True):
    F.simple_block(id, {'parent': 'minecraft:block/cube_all', 'textures': {'all': no('block/' + id)}})


def loot_dropping(id, drops, silk_self=True):
    """Like vanilla stone: the block itself with silk touch, else `drops` (survives explosion)."""
    children = []
    if silk_self:
        children.append({'type': 'minecraft:item', 'name': no(id), 'conditions': [F.SILK]})
    children.append({'type': 'minecraft:item', 'name': no(drops), 'conditions': [{'condition': 'minecraft:survives_explosion'}]})
    F.loot_table(id, [{'rolls': 1.0, 'bonus_rolls': 0.0, 'entries': [{'type': 'minecraft:alternatives', 'children': children}]}])


SODS = ('twilight_sod', 'silver_turf', 'heather_turf', 'silverwood_duff', 'gloam_peat')


def build_ground():
    side_bottom = face('gloam_loam')
    tex('gloam_loam', side_bottom[0])
    for n in SODS:
        top = face(n + '_top')
        tex(n + '_top', top[0], top[1] or None)
        tex(n + '_side', face(n + '_side')[0])
        F.simple_block(n, {'parent': 'minecraft:block/cube_bottom_top', 'textures': {'bottom': no('block/gloam_loam'), 'side': no('block/' + n + '_side'), 'top': no('block/' + n + '_top')}}, loot=False)
        loot_dropping(n, 'gloam_loam')
    block_cube('gloam_loam')
    for n in ('pale_gravel', 'mirror_sand'):
        tex(n, face(n)[0])
        block_cube(n, True)
    F.loot_table('pale_gravel', [{'rolls': 1.0, 'bonus_rolls': 0.0, 'entries': [{'type': 'minecraft:alternatives', 'children': [
        {'type': 'minecraft:item', 'name': no('pale_gravel'), 'conditions': [F.SILK]},
        {'type': 'minecraft:item', 'name': 'minecraft:flint', 'conditions': [{'condition': 'minecraft:survives_explosion'}, {'condition': 'minecraft:table_bonus', 'enchantment': 'minecraft:fortune', 'chances': [0.1, 0.14285715, 0.25, 1.0]}]},
        {'type': 'minecraft:item', 'name': no('pale_gravel'), 'conditions': [{'condition': 'minecraft:survives_explosion'}]}]}]}])
    F.loot_self('mirror_sand')
    F.btag('minecraft:dirt', *SODS, 'gloam_loam')
    F.btag('minecraft:sand', 'mirror_sand')
    F.itag('minecraft:sand', 'mirror_sand')
    F.itag('minecraft:smelts_to_glass', 'mirror_sand')
    F.btag('minecraft:mineable/shovel', *SODS, 'gloam_loam', 'pale_gravel', 'mirror_sand')
    F.btag('minecraft:animals_spawnable_on', *SODS)
    F.btag('minecraft:bamboo_plantable_on', *SODS, 'gloam_loam', 'mirror_sand', 'pale_gravel')
    F.btag('minecraft:sword_efficient', 'mist_moss')
    for n in (*SODS, 'gloam_loam', 'pale_gravel', 'mirror_sand'):
        reg_name(n)
        BLOCKS.append(n)


def build_stone():
    for n in ('gloamstone', 'cobbled_gloamstone', 'polished_gloamstone', 'gloamstone_bricks'):
        im, emit = face(n)
        tex(n, im)
        block_cube(n)
    im, _ = face('chiseled_gloamstone')
    tex('chiseled_gloamstone', im)
    tex('chiseled_gloamstone_top', face('chiseled_gloamstone_top')[0])
    F.simple_block('chiseled_gloamstone', {'parent': 'minecraft:block/cube_column', 'textures': {'end': no('block/chiseled_gloamstone_top'), 'side': no('block/chiseled_gloamstone')}})
    # natural gloamstone drops the cobbled block, like stone
    F.loot_table('gloamstone', [{'rolls': 1.0, 'bonus_rolls': 0.0, 'entries': [{'type': 'minecraft:alternatives', 'children': [
        {'type': 'minecraft:item', 'name': no('gloamstone'), 'conditions': [F.SILK]},
        {'type': 'minecraft:item', 'name': no('cobbled_gloamstone'), 'conditions': [{'condition': 'minecraft:survives_explosion'}]}]}]}])
    for base, shapes in STONE_SHAPES.items():
        for s in shapes:
            b = base
            if s == 'stairs':
                F.stairs_and_slab(b + '_stairs', b + '_slab', base, no('block/' + base)) if 'slab' in shapes else None
            elif s == 'wall':
                vb = 'cobblestone_' if base.startswith('cobbled') else 'stone_brick_'
                copy_family(vb, b + '_', 'wall', {'minecraft:block/cobblestone': no('block/' + base), 'minecraft:block/stone_bricks': no('block/' + base)})
    # recipes: furnace for the cobbled block, masonry like vanilla stone, stonecutter shortcuts
    recipe('gloamstone_from_smelting', {'type': 'minecraft:smelting', 'category': 'blocks', 'cookingtime': 200, 'experience': 0.1,
                                         'ingredient': no('cobbled_gloamstone'), 'result': {'id': no('gloamstone')}})
    shaped('polished_gloamstone', ['##', '##'], {'#': 'gloamstone'}, 'polished_gloamstone', 4)
    shaped('gloamstone_bricks', ['##', '##'], {'#': 'polished_gloamstone'}, 'gloamstone_bricks', 4)
    shaped('chiseled_gloamstone', ['#', '#'], {'#': 'gloamstone_bricks_slab'}, 'chiseled_gloamstone', 1)
    for base, shapes in STONE_SHAPES.items():
        b = base
        shaped(b + '_stairs', ['#  ', '## ', '###'], {'#': base}, b + '_stairs', 4)
        shaped(b + '_slab', ['###'], {'#': base}, b + '_slab', 6)
        if 'wall' in shapes:
            shaped(b + '_wall', ['###', '###'], {'#': base}, b + '_wall', 6, 'misc')
        for s in shapes:
            cutting(base, b + '_' + s, 2 if s == 'slab' else 1)
    cutting('gloamstone', 'cobbled_gloamstone', 1)
    cutting('gloamstone', 'polished_gloamstone', 1)
    cutting('gloamstone', 'gloamstone_bricks', 1)
    cutting('polished_gloamstone', 'gloamstone_bricks', 1)
    cutting('gloamstone_bricks', 'chiseled_gloamstone', 1)
    F.btag('minecraft:mineable/pickaxe', 'gloamstone', 'cobbled_gloamstone', 'polished_gloamstone', 'gloamstone_bricks', 'chiseled_gloamstone')
    F.btag('minecraft:stone_ore_replaceables', 'gloamstone')
    F.btag('minecraft:base_stone_overworld', 'gloamstone')
    F.itag('minecraft:stone_crafting_materials', 'cobbled_gloamstone')
    F.itag('minecraft:stone_tool_materials', 'cobbled_gloamstone')
    F.itag('minecraft:stone_bricks', 'gloamstone_bricks')
    F.btag('minecraft:stone_bricks', 'gloamstone_bricks')
    for base, shapes in STONE_SHAPES.items():
        b = base
        for s in shapes:
            F.btag('minecraft:mineable/pickaxe', f'{b}_{s}')
            for t in ({'stairs': 'stairs', 'slab': 'slabs', 'wall': 'walls'}[s],):
                F.btag('minecraft:' + t, f'{b}_{s}')
                F.itag('minecraft:' + t, f'{b}_{s}')
    for n in ('gloamstone', 'cobbled_gloamstone', 'polished_gloamstone', 'gloamstone_bricks', 'chiseled_gloamstone'):
        reg_name(n)
        BLOCKS.append(n)
        if n in ('cobbled_gloamstone', 'polished_gloamstone', 'gloamstone_bricks'):
            b = n
            for s in STONE_SHAPES[n]:
                reg_name(f'{b}_{s}')
                BLOCKS.append(f'{b}_{s}')


def build_wood():
    log, slog = W + '_log', 'stripped_' + W + '_log'
    for n in (log, log + '_top', slog, slog + '_top', W + '_planks'):
        tex(n, face(n)[0])
    side, end = no('block/' + log), no('block/' + log + '_top')
    F.model(log, {'parent': 'minecraft:block/cube_column', 'textures': {'end': end, 'side': side}})
    F.model(log + '_horizontal', {'parent': 'minecraft:block/cube_column_horizontal', 'textures': {'end': end, 'side': side}})
    F.state(log, {'variants': {'axis=x': {'model': no('block/' + log + '_horizontal'), 'x': 90, 'y': 90}, 'axis=y': {'model': no('block/' + log)},
                               'axis=z': {'model': no('block/' + log + '_horizontal'), 'x': 90}}})
    s_side, s_end = no('block/' + slog), no('block/' + slog + '_top')
    F.model(slog, {'parent': 'minecraft:block/cube_column', 'textures': {'end': s_end, 'side': s_side}})
    F.model(slog + '_horizontal', {'parent': 'minecraft:block/cube_column_horizontal', 'textures': {'end': s_end, 'side': s_side}})
    F.state(slog, {'variants': {'axis=x': {'model': no('block/' + slog + '_horizontal'), 'x': 90, 'y': 90}, 'axis=y': {'model': no('block/' + slog)},
                                'axis=z': {'model': no('block/' + slog + '_horizontal'), 'x': 90}}})
    for i in (log, slog):
        F.item_def(i, no('block/' + i))
        F.loot_self(i)
    planks = W + '_planks'
    block_cube(planks)
    F.stairs_and_slab(W + '_stairs', W + '_slab', planks, no('block/' + planks))
    # leaves, sapling
    im, _ = SP.leaves()
    tex(W + '_leaves', im)
    F.simple_block(W + '_leaves', {'parent': 'minecraft:block/leaves', 'render_type': 'minecraft:cutout_mipped', 'textures': {'all': no('block/' + W + '_leaves')}}, loot=False)
    sap = no('item/' + W + '_sapling')
    F.loot_table(W + '_leaves', [
        {'rolls': 1.0, 'bonus_rolls': 0.0, 'entries': [{'type': 'minecraft:alternatives', 'children': [
            {'type': 'minecraft:item', 'name': no(W + '_leaves'), 'conditions': [F.SHEARS_OR_SILK]},
            {'type': 'minecraft:item', 'name': no(W + '_sapling'), 'conditions': [{'condition': 'minecraft:survives_explosion'},
             {'condition': 'minecraft:table_bonus', 'enchantment': 'minecraft:fortune', 'chances': [0.05, 0.0625, 0.083333336, 0.1]}]}]}]},
        {'rolls': 1.0, 'bonus_rolls': 0.0, 'conditions': [{'condition': 'minecraft:inverted', 'term': F.SHEARS_OR_SILK}],
         'entries': [{'type': 'minecraft:item', 'name': 'minecraft:stick', 'conditions': [
             {'condition': 'minecraft:table_bonus', 'enchantment': 'minecraft:fortune', 'chances': [0.02, 0.022222223, 0.025, 0.033333335, 0.1]}],
             'functions': [{'function': 'minecraft:set_count', 'add': False, 'count': {'type': 'minecraft:uniform', 'min': 1.0, 'max': 2.0}},
                           {'function': 'minecraft:explosion_decay'}]}]}])
    im, _ = SP.sapling()
    tex(W + '_sapling', im)
    F.simple_block(W + '_sapling', F.cross(no('block/' + W + '_sapling')))
    # stage property: both stages use the same model
    F.state(W + '_sapling', {'variants': {'stage=0': {'model': no('block/' + W + '_sapling')}, 'stage=1': {'model': no('block/' + W + '_sapling')}}})
    F.flat_item(W + '_sapling', no('block/' + W + '_sapling'))
    # survival kit copied from the oak pieces
    top, bottom, trap, icon = door_textures(Image.open(F.TEX / 'block' / (planks + '.png')).convert('RGBA'))
    tex(W + '_door_top', top)
    tex(W + '_door_bottom', bottom)
    tex(W + '_trapdoor', trap)
    tex(W + '_door', icon, kind='item')
    tmap = {'minecraft:block/oak_planks': no('block/' + planks), 'minecraft:block/oak_door_top': no('block/' + W + '_door_top'),
            'minecraft:block/oak_door_bottom': no('block/' + W + '_door_bottom'), 'minecraft:block/oak_trapdoor': no('block/' + W + '_trapdoor')}
    for piece in PIECES:
        copy_family('oak_', W + '_', piece, tmap)
    p = no(planks)
    stick = 'minecraft:stick'
    shapeless(planks, ['#noctis:ghostwood_logs'], planks, 4, 'building', 'planks')
    shaped(W + '_stairs', ['#  ', '## ', '###'], {'#': planks}, W + '_stairs', 4, group='wooden_stairs')
    shaped(W + '_slab', ['###'], {'#': planks}, W + '_slab', 6, group='wooden_slab')
    shaped(W + '_fence', ['W#W', 'W#W'], {'#': stick, 'W': planks}, W + '_fence', 3, 'misc', 'wooden_fence')
    shaped(W + '_fence_gate', ['#W#', '#W#'], {'#': stick, 'W': planks}, W + '_fence_gate', 1, 'redstone', 'wooden_fence_gate')
    shaped(W + '_door', ['##', '##', '##'], {'#': planks}, W + '_door', 3, 'redstone', 'wooden_door')
    shaped(W + '_trapdoor', ['###', '###'], {'#': planks}, W + '_trapdoor', 2, 'redstone', 'wooden_trapdoor')
    shapeless(W + '_button', [planks], W + '_button', 1, 'redstone', 'wooden_button')
    shaped(W + '_pressure_plate', ['##'], {'#': planks}, W + '_pressure_plate', 1, 'redstone', 'wooden_pressure_plate')
    F.itag('noctis:ghostwood_logs', log, slog)
    for t in ('logs', 'logs_that_burn'):
        F.btag('minecraft:' + t, log, slog)
        F.itag('minecraft:' + t, log, slog)
    for t, ids in {'planks': [planks], 'wooden_stairs': [W + '_stairs'], 'wooden_slabs': [W + '_slab'], 'wooden_fences': [W + '_fence'],
                   'fence_gates': [W + '_fence_gate'], 'wooden_doors': [W + '_door'], 'wooden_trapdoors': [W + '_trapdoor'],
                   'wooden_buttons': [W + '_button'], 'wooden_pressure_plates': [W + '_pressure_plate'], 'leaves': [W + '_leaves'], 'saplings': [W + '_sapling']}.items():
        F.btag('minecraft:' + t, *ids)
        F.itag('minecraft:' + t, *ids)
    F.btag('minecraft:fences', W + '_fence')
    F.itag('minecraft:fences', W + '_fence')
    F.btag('minecraft:mineable/axe', log, slog, planks, W + '_stairs', W + '_slab', *[f'{W}_{x}' for x in PIECES])
    F.btag('minecraft:mineable/hoe', W + '_leaves')
    F.btag('minecraft:completes_find_tree_tutorial', log)
    F.itag('minecraft:completes_find_tree_tutorial', log)
    F.btag('minecraft:replaceable_by_trees', W + '_leaves', W + '_sapling')
    for n in (log, slog, planks, W + '_stairs', W + '_slab', *[f'{W}_{x}' for x in PIECES], W + '_leaves', W + '_sapling'):
        reg_name(n, 'item' if False else 'block')
        BLOCKS.append(n)


def build_plants():
    for n in SP_PLANTS:
        im, emit = SP.ALL[n]()
        tex(n, im, emit or None)
        t = no('block/' + n)
        glow = F.glow_overlay(n, im, [(x, y, e) for x, y, e in emit], 150) if any(e >= 150 for _, _, e in emit) else None
        F.simple_block(n, F.cross(t, glow))
        F.flat_item(n, t)
        F.btag('minecraft:replaceable_by_trees', n)
        F.btag('minecraft:sword_efficient', n)
        reg_name(n)
        BLOCKS.append(n)
    for n in ('silverbloom', 'spirit_lantern'):
        F.btag('minecraft:small_flowers', n)
        F.itag('minecraft:small_flowers', n)
    # mist moss: a carpet
    tex('mist_moss', face('mist_moss')[0])
    F.simple_block('mist_moss', {'parent': 'minecraft:block/carpet', 'textures': {'wool': no('block/mist_moss')}})
    F.btag('minecraft:mineable/hoe', 'mist_moss')
    F.btag('minecraft:replaceable_by_trees', 'mist_moss')
    reg_name('mist_moss')
    BLOCKS.append('mist_moss')


SP_PLANTS = ['silverbloom', 'wisp_reed', 'spirit_lantern', 'glow_caps']


def build_glass():
    im, _ = SP.mirror_glass()
    tex('mirror_glass', im, smooth=240)
    F.simple_block('mirror_glass', {'parent': 'minecraft:block/cube_all', 'render_type': 'minecraft:translucent', 'textures': {'all': no('block/mirror_glass')}}, loot=False)
    F.loot_table('mirror_glass', [{'rolls': 1.0, 'bonus_rolls': 0.0, 'conditions': [F.SILK], 'entries': [{'type': 'minecraft:item', 'name': no('mirror_glass')}]}])
    pim, _ = SP.mirror_pane_top()
    tex('mirror_glass_pane_top', pim)
    tmap = {'"minecraft:block/glass_pane_top"': '"' + no('block/mirror_glass_pane_top') + '"', '"minecraft:block/glass"': '"' + no('block/mirror_glass') + '"'}
    copy_family('glass_', 'mirror_glass_', 'pane', {}) if False else None
    old, new = 'glass_pane', 'mirror_glass_pane'
    state = rename(vanilla(f'assets/minecraft/blockstates/{old}.json'), 'glass_pane', 'mirror_glass_pane')
    put(A / f'blockstates/{new}.json', state)
    for m in sorted(set(re.findall(r'noctis:block/(mirror_glass_pane[a-z_]*)', json.dumps(state)))):
        src = m.replace('mirror_glass_pane', 'glass_pane', 1)
        text = json.dumps(vanilla(f'assets/minecraft/models/block/{src}.json'))
        for a, b in tmap.items():
            text = text.replace(a, b)
        put(A / f'models/block/{m}.json', json.loads(text))
    F.flat_item('mirror_glass_pane', no('block/mirror_glass'))
    F.loot_table('mirror_glass_pane', [{'rolls': 1.0, 'bonus_rolls': 0.0, 'conditions': [F.SILK], 'entries': [{'type': 'minecraft:item', 'name': no('mirror_glass_pane')}]}])
    shapeless('mirror_glass', ['minecraft:glass'] * 4 + ['noctis:mirror_silver'], 'mirror_glass', 4, 'building')
    shaped('mirror_glass_pane', ['###', '###'], {'#': 'mirror_glass'}, 'mirror_glass_pane', 16, 'misc')
    F.btag('minecraft:impermeable', 'mirror_glass')
    F.btag('minecraft:panes', 'mirror_glass_pane') if False else None
    for n in ('mirror_glass', 'mirror_glass_pane'):
        reg_name(n)
        BLOCKS.append(n)


def build_misc():
    # the monolith: a plinth and a slim stele with a polished face on both broad sides
    tex('mirror_monolith_side', face('mirror_monolith_side')[0])
    tex('mirror_monolith_face', face('mirror_monolith_face')[0], smooth=245)
    side, fc = '#side', '#face'
    els = [
        {'from': [1, 0, 4], 'to': [15, 2, 12], 'faces': {f: {'texture': side, 'uv': [1, 14, 15, 16] if f in ('north', 'south', 'west', 'east') else [1, 4, 15, 12]} for f in ('north', 'south', 'west', 'east', 'up', 'down')}},
        {'from': [2, 2, 5], 'to': [14, 16, 11], 'faces': {'north': {'texture': fc, 'uv': [2, 0, 14, 14]}, 'south': {'texture': fc, 'uv': [2, 0, 14, 14]},
                                                         'west': {'texture': side, 'uv': [5, 0, 11, 14]}, 'east': {'texture': side, 'uv': [5, 0, 11, 14]},
                                                         'up': {'texture': side, 'uv': [2, 5, 14, 11]}}},
    ]
    F.model('mirror_monolith', {'parent': 'minecraft:block/block', 'textures': {'particle': no('block/mirror_monolith_side'), 'side': no('block/mirror_monolith_side'), 'face': no('block/mirror_monolith_face')}, 'elements': els})
    F.state('mirror_monolith', {'variants': {f'facing={f}': ({'model': no('block/mirror_monolith')} | ({'y': y} if y else {})) for f, y in (('north', 0), ('east', 90), ('south', 180), ('west', 270))}})
    F.item_def('mirror_monolith', no('block/mirror_monolith'))
    F.loot_self('mirror_monolith')
    shaped('mirror_monolith', [' G ', ' C ', ' P '], {'G': 'mirror_glass', 'C': 'chiseled_gloamstone', 'P': 'polished_gloamstone'}, 'mirror_monolith', 1, 'misc')
    F.btag('minecraft:mineable/pickaxe', 'mirror_monolith', 'spirit_lamp')
    # lamp
    im, emit = face('spirit_lamp')
    tex('spirit_lamp', im, emit, smooth=200)
    block_cube('spirit_lamp')
    shaped('spirit_lamp', ['QGQ', 'DLD', 'QGQ'], {'Q': 'spirit_quartz', 'G': 'mirror_glass', 'D': 'minecraft:glowstone_dust', 'L': 'minecraft:lantern'}, 'spirit_lamp', 2, 'building')
    # ores and materials
    for ore, item in (('spirit_quartz_ore', 'spirit_quartz'), ('mirror_silver_ore', 'mirror_silver')):
        im, emit = face(ore)
        tex(ore, im, emit or None, smooth=235 if emit else None)
        block_cube(ore)
        F.loot_ore(ore, item) if False else None
        F.loot_table(ore, [{'rolls': 1.0, 'bonus_rolls': 0.0, 'entries': [{'type': 'minecraft:alternatives', 'children': [
            {'type': 'minecraft:item', 'name': no(ore), 'conditions': [F.SILK]},
            {'type': 'minecraft:item', 'name': no(item), 'functions': [
                {'function': 'minecraft:set_count', 'add': False, 'count': {'type': 'minecraft:uniform', 'min': 1.0, 'max': 2.0}} if ore.startswith('mirror') else {'function': 'minecraft:set_count', 'add': False, 'count': 1.0},
                {'function': 'minecraft:apply_bonus', 'enchantment': 'minecraft:fortune', 'formula': 'minecraft:ore_drops'},
                {'function': 'minecraft:explosion_decay'}]}]}]}])
        F.btag('minecraft:mineable/pickaxe', ore)
        F.btag('minecraft:needs_stone_tool', ore)
        reg_name(ore)
        BLOCKS.append(ore)
    for n in ('spirit_quartz', 'mirror_silver', 'spirit_pearl'):
        im, emit = SP.ALL[n]()
        tex(n, im, None, kind='item')
        F.flat_item(n, no('item/' + n))
        reg_name(n, 'item')
    for n in ('mirror_monolith', 'spirit_lamp'):
        reg_name(n)
        BLOCKS.append(n)
    # the ores also smelt, so a raw find in a chest still has a use: nothing to cook, the ores drop the finished materials.
    F.itag('minecraft:trim_materials', 'spirit_quartz') if False else None


# ------------------------------------------------------------------------------------------------------------------ write
def write_all():
    build_ground()
    build_stone()
    build_wood()
    build_plants()
    build_glass()
    build_misc()
    known = {n.rsplit('/', 1)[1][:-5] for n in Z.namelist() if n.startswith('assets/minecraft/items/') and n.endswith('.json')}
    ours = {p.stem for p in (A / 'items').glob('*.json')}
    for k, r in RECIPES.items():
        ings = r.get('ingredients', []) + ([r['ingredient']] if 'ingredient' in r else []) + list(r.get('key', {}).values())
        for i in ings:
            if i.startswith('#'):
                continue
            ns, path = i.split(':')
            assert (path in known if ns == 'minecraft' else path in ours), (k, i)
        put(D / 'recipe/limiar' / (k + '.json'), r)
    F.merge_tags('block', {t: v for t, v in F.BTAGS.items()})
    F.merge_tags('item', {t: v for t, v in F.ITAGS.items()})
    for lg, extra in (('en_us', F.LANG), ('pt_br', PT)):
        p = A / 'lang' / (lg + '.json')
        d = json.loads(p.read_text(encoding='utf8'))
        added = {k: v for k, v in extra.items() if d.get(k) != v}
        d.update(added)
        p.write_text(json.dumps(d, indent=2, ensure_ascii=False) + '\n', encoding='utf8')
    import limiar_lang
    limiar_lang.apply()
    print(len(BLOCKS), 'blocks with items,', len(RECIPES), 'recipes')


# ------------------------------------------------------------------------------------------------------------------ review
VANILLA_PEER = [('gloamstone', 'stone'), ('cobbled_gloamstone', 'cobblestone'), ('polished_gloamstone', 'polished_andesite'), ('gloamstone_bricks', 'stone_bricks'),
                ('chiseled_gloamstone', 'chiseled_stone_bricks'), ('twilight_sod_top', 'grass_block_top'), ('twilight_sod_side', 'grass_block_side'), ('silver_turf_top', 'grass_block_top'), ('heather_turf_top', 'mycelium_top'), ('silverwood_duff_top', 'podzol_top'), ('gloam_peat_top', 'mud'),
                ('gloam_loam', 'dirt'), ('pale_gravel', 'gravel'), ('mirror_sand', 'sand'), ('ghostwood_planks', 'birch_planks'), ('ghostwood_log', 'birch_log'),
                ('ghostwood_log_top', 'birch_log_top'), ('stripped_ghostwood_log', 'stripped_birch_log'), ('spirit_quartz_ore', 'diamond_ore'),
                ('mirror_silver_ore', 'iron_ore'), ('spirit_lamp', 'sea_lantern'), ('mist_moss', 'moss_block'), ('mirror_monolith_face', 'polished_andesite'),
                ('mirror_monolith_side', 'andesite')]


def vtex(n, kind='block'):
    return Image.open(io.BytesIO(Z.read(f'assets/minecraft/textures/{kind}/{n}.png'))).convert('RGBA')


def sheet():
    """Each Limiar face as a 3x3 wall at 1x scale-up beside its nearest vanilla peer, then the sprites on the inventory grey."""
    S = 4
    tile = 16 * S
    per_row = 10
    rows = (len(VANILLA_PEER) + per_row - 1) // per_row
    cell = tile * 3 + 8
    im = Image.new('RGB', (per_row * cell + 8, rows * 2 * cell + 8), (139, 139, 139))
    for i, (a, b) in enumerate(VANILLA_PEER):
        col, row = i % per_row, i // per_row
        for j, src in enumerate((Image.open(F.TEX / 'block' / (a + '.png')).convert('RGBA'), vtex(b))):
            if b == 'grass_block_top' and j == 1:
                arr = np.asarray(src).astype(float)
                arr[..., :3] *= np.array([121, 192, 90]) / 255
                src = Image.fromarray(arr.astype(np.uint8))
            big = src.crop((0, 0, 16, 16)).resize((tile, tile), Image.NEAREST)
            x0, y0 = 8 + col * cell, 8 + (row * 2 + j) * cell
            for u in range(3):
                for v in range(3):
                    im.paste(big, (x0 + u * tile, y0 + v * tile))
    out = ROOT / 'docs/gallery/limiar-blocks-0.3.png'
    im.save(out)
    # sprites
    sc = 6
    names = list(SP.ALL)
    sp = Image.new('RGB', (len(names) * (16 * sc + 8) + 8, 2 * (16 * sc + 8) + 8), (139, 139, 139))
    peers = {'silverbloom': ('block', 'azure_bluet'), 'wisp_reed': ('block', 'sugar_cane'), 'spirit_lantern': ('block', 'torchflower'), 'glow_caps': ('block', 'red_mushroom'),
             'ghostwood_sapling': ('block', 'birch_sapling'), 'ghostwood_leaves': ('block', 'birch_leaves'), 'mirror_glass': ('block', 'glass'),
             'mirror_glass_pane_top': ('block', 'glass_pane_top'), 'spirit_quartz': ('item', 'quartz'), 'mirror_silver': ('item', 'iron_ingot'), 'spirit_pearl': ('item', 'ender_pearl')}
    for i, n in enumerate(names):
        ours, _ = SP.ALL[n]()
        kind, peer = peers[n]
        for j, src in enumerate((ours, vtex(peer, kind))):
            back = Image.new('RGBA', (16, 16), (139, 139, 139, 255))
            if peer in ('birch_leaves',) and j == 1:
                arr = np.asarray(src).astype(float)
                arr[..., :3] *= np.array([128, 167, 85]) / 255
                src = Image.fromarray(arr.astype(np.uint8))
            back.alpha_composite(src.crop((0, 0, 16, 16)))
            sp.paste(back.convert('RGB').resize((16 * sc, 16 * sc), Image.NEAREST), (8 + i * (16 * sc + 8), 8 + j * (16 * sc + 8)))
    sp.save(ROOT / 'docs/gallery/limiar-blocks-sprites-0.3.png')
    print('sheets written')


if __name__ == '__main__':
    write_all()
    if '--sheet' in sys.argv:
        sheet()
