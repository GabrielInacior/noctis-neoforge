"""Survival kit for Gehena: every wood gets a fence, gate, door, trapdoor, button and pressure
plate, and every biome stone a brick wall. Models, blockstates and loot are copied from the
vanilla oak / stone-brick versions and renamed; door and trapdoor textures are cut from each
wood's planks. Tags put everything into the vanilla families so vanilla recipes accept it.
"""
import json, re, zipfile
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / 'src/main/resources'
A, D = RES / 'assets/noctis', RES / 'data/noctis'
JAR = next((ROOT / 'build/moddev/artifacts').glob('minecraft-patched-*-merged.jar'))
z = zipfile.ZipFile(JAR)
WOODS = ['thornwood', 'mournwood', 'bonewood', 'glasswillow', 'cinderwood', 'frostpine', 'dunecypress']
WALLED = ['rosestone', 'gravemire', 'ivorite', 'bloodcoral_rock', 'mirrorstone', 'cinderslate', 'spirestone',
          'rimeslate', 'saltstone', 'dunesandstone', 'veinrock', 'hollowstone', 'catacomb_slate']
PIECES = ['fence', 'fence_gate', 'door', 'trapdoor', 'button', 'pressure_plate']


def vanilla(path):
    return json.loads(z.read(path).decode())


def put(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding='utf-8')


def rename(obj, old, new):
    text = json.dumps(obj)
    text = text.replace('minecraft:block/' + old, 'noctis:block/' + new).replace('minecraft:item/' + old, 'noctis:item/' + new)
    text = text.replace('"minecraft:' + old, '"noctis:' + new)
    return json.loads(text)


def copy_family(old_prefix, new_prefix, piece, texture_map):
    """Copies blockstate, every model it names, item definition and loot of a vanilla block."""
    old, new = old_prefix + piece, new_prefix + piece
    state = rename(vanilla(f'assets/minecraft/blockstates/{old}.json'), old_prefix, new_prefix)
    put(A / f'blockstates/{new}.json', state)
    models = set(re.findall(r'noctis:block/(' + re.escape(new_prefix) + r'[a-z_]*)', json.dumps(state)))
    item = vanilla(f'assets/minecraft/items/{old}.json')
    models |= set(re.findall(r'minecraft:block/(' + re.escape(old_prefix) + r'[a-z_]*)', json.dumps(item)))
    for m in sorted(models):
        src = m.replace(new_prefix, old_prefix, 1)
        model = vanilla(f'assets/minecraft/models/block/{src}.json')
        text = json.dumps(model)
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


def planks(w):
    return Image.open(A / f'textures/block/{w}_planks.png').convert('RGBA')


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3]) + (c[3],)


def door_textures(w):
    """Vertical boards from the planks, a darker frame, a window up top and a latch below."""
    p = planks(w).transpose(Image.Transpose.ROTATE_90)
    top, bottom = p.copy(), p.copy()
    for im, window in ((top, True), (bottom, False)):
        px = im.load()
        for i in range(16):
            for (x, y) in ((0, i), (15, i)):
                px[x, y] = shade(px[x, y], .62)
            if window and i in (0,):
                px[i, 0] = shade(px[i, 0], .62)
            if not window and i == 15:
                px[i, 15] = shade(px[i, 15], .62)
        if window:
            for x in range(3, 13):
                for y in range(3, 10):
                    if x in (3, 12) or y in (3, 9) or x == 7 or x == 8 or y == 6:
                        px[x, y] = shade(px[x, y], .55)
                    else:
                        px[x, y] = (24, 14, 26, 0) if (x + y) % 7 else (40, 26, 44, 0)
        else:
            for x in range(3, 13):
                for y in range(3, 13):
                    if x in (3, 12) or y in (3, 12):
                        px[x, y] = shade(px[x, y], .7)
            px[12, 1], px[12, 2], px[13, 1] = (40, 36, 44, 255), (70, 64, 74, 255), (40, 36, 44, 255)
    top.save(A / f'textures/block/{w}_door_top.png')
    bottom.save(A / f'textures/block/{w}_door_bottom.png')
    trap = planks(w).transpose(Image.Transpose.ROTATE_90)
    px = trap.load()
    for i in range(16):
        for (x, y) in ((0, i), (15, i), (i, 0), (i, 15)):
            px[x, y] = shade(px[x, y], .6)
    for (x0, y0) in ((3, 3), (9, 3), (3, 9), (9, 9)):
        for x in range(x0, x0 + 4):
            for y in range(y0, y0 + 4):
                px[x, y] = (0, 0, 0, 0)
    trap.save(A / f'textures/block/{w}_trapdoor.png')
    # Item icon: the door squeezed to vanilla's door icon footprint (columns 4..11).
    icon = Image.new('RGBA', (16, 16))
    tall = Image.new('RGBA', (16, 32))
    tall.paste(top, (0, 0))
    tall.paste(bottom, (0, 16))
    small = tall.resize((8, 16), Image.NEAREST)
    icon.paste(small, (4, 0))
    ipx = icon.load()
    for y in range(16):
        ipx[4, y] = shade(ipx[4, y], .6) if ipx[4, y][3] else ipx[4, y]
        ipx[11, y] = shade(ipx[11, y], .6) if ipx[11, y][3] else ipx[11, y]
    icon.save(A / f'textures/item/{w}_door.png')


def recipe(name, data):
    put(D / f'recipe/survival/{name}.json', data)


lang_path = A / 'lang/en_us.json'
lang = json.loads(lang_path.read_text(encoding='utf-8'))
tags = {}


def tag(kind, name, value):
    tags.setdefault((kind, name), []).append(value)


def nice(s):
    return ' '.join(x.capitalize() for x in s.split('_'))


for w in WOODS:
    tex = {'minecraft:block/oak_planks': f'noctis:block/{w}_planks', 'minecraft:block/oak_door_top': f'noctis:block/{w}_door_top',
           'minecraft:block/oak_door_bottom': f'noctis:block/{w}_door_bottom', 'minecraft:block/oak_trapdoor': f'noctis:block/{w}_trapdoor'}
    door_textures(w)
    for piece in PIECES:
        copy_family('oak_', w + '_', piece, tex)
        lang[f'block.noctis.{w}_{piece}'] = nice(f'{w}_{piece}')
        tag('block', 'mineable/axe', f'noctis:{w}_{piece}')
    plank, stick = f'noctis:{w}_planks', 'minecraft:stick'
    recipe(f'{w}_fence', {'type': 'minecraft:crafting_shaped', 'category': 'misc', 'group': 'wooden_fence', 'key': {'#': stick, 'W': plank}, 'pattern': ['W#W', 'W#W'], 'result': {'count': 3, 'id': f'noctis:{w}_fence'}})
    recipe(f'{w}_fence_gate', {'type': 'minecraft:crafting_shaped', 'category': 'redstone', 'group': 'wooden_fence_gate', 'key': {'#': stick, 'W': plank}, 'pattern': ['#W#', '#W#'], 'result': {'id': f'noctis:{w}_fence_gate'}})
    recipe(f'{w}_door', {'type': 'minecraft:crafting_shaped', 'category': 'redstone', 'group': 'wooden_door', 'key': {'#': plank}, 'pattern': ['##', '##', '##'], 'result': {'count': 3, 'id': f'noctis:{w}_door'}})
    recipe(f'{w}_trapdoor', {'type': 'minecraft:crafting_shaped', 'category': 'redstone', 'group': 'wooden_trapdoor', 'key': {'#': plank}, 'pattern': ['###', '###'], 'result': {'count': 2, 'id': f'noctis:{w}_trapdoor'}})
    recipe(f'{w}_button', {'type': 'minecraft:crafting_shapeless', 'category': 'redstone', 'group': 'wooden_button', 'ingredients': [plank], 'result': {'id': f'noctis:{w}_button'}})
    recipe(f'{w}_pressure_plate', {'type': 'minecraft:crafting_shaped', 'category': 'redstone', 'group': 'wooden_pressure_plate', 'key': {'#': plank}, 'pattern': ['##'], 'result': {'id': f'noctis:{w}_pressure_plate'}})
    for kind in ('block', 'item'):
        tag(kind, 'wooden_fences', f'noctis:{w}_fence')
        tag(kind, 'fence_gates', f'noctis:{w}_fence_gate')
        tag(kind, 'wooden_doors', f'noctis:{w}_door')
        tag(kind, 'wooden_trapdoors', f'noctis:{w}_trapdoor')
        tag(kind, 'wooden_buttons', f'noctis:{w}_button')
        tag(kind, 'wooden_pressure_plates', f'noctis:{w}_pressure_plate')

for s in WALLED:
    tex = {'minecraft:block/stone_bricks': f'noctis:block/{s}_bricks'}
    copy_family('stone_brick_', s + '_brick_', 'wall', tex)
    lang[f'block.noctis.{s}_brick_wall'] = nice(f'{s}_brick_wall')
    recipe(f'{s}_brick_wall', {'type': 'minecraft:crafting_shaped', 'category': 'misc', 'key': {'#': f'noctis:{s}_bricks'}, 'pattern': ['###', '###'], 'result': {'count': 6, 'id': f'noctis:{s}_brick_wall'}})
    tag('block', 'mineable/pickaxe', f'noctis:{s}_brick_wall')
    tag('block', 'walls', f'noctis:{s}_brick_wall')
    tag('item', 'walls', f'noctis:{s}_brick_wall')

for (kind, name), values in tags.items():
    path = RES / f'data/minecraft/tags/{kind}/{name}.json'
    data = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {'replace': False, 'values': []}
    for v in values:
        if v not in data['values']:
            data['values'].append(v)
    put(path, data)

lang = json.loads(lang_path.read_text(encoding='utf-8')) | {k: v for k, v in lang.items() if k.startswith('block.noctis.') and any(k.endswith(p) for p in PIECES + ['brick_wall'])}
lang_path.write_text(json.dumps(dict(sorted(lang.items())), indent=2, ensure_ascii=False), encoding='utf-8')
print(len(WOODS) * len(PIECES) + len(WALLED), 'blocks')
