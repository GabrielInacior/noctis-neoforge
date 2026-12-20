"""Data and client resources for gear tiers, runes, sockets and signature weapons.

Run from the project root after tools/sprites.py. Writes item definitions with socket overlays,
worn armor textures, recipes, loot tables, tags and translations. Uses Pillow only.
"""
import json
from pathlib import Path
from PIL import Image

from atelier import RAMPS, RES, TEX, mix, ramp, rgb
from sprites import CLANS, GEHENA, LEAD, PACT_OF, SETS_ALL, TIERS, GLYPH, SOCKET, kit

A = RES / 'assets/noctis'
D = RES / 'data/noctis'


def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2))


def no(x):
    return 'noctis:' + x


lang = json.loads((A / 'lang/en_us.json').read_text())
PARTS = ['helmet', 'chestplate', 'leggings', 'boots', 'blade']
BLADES = {'vesper': 'Sanguine Edge', 'strigoi': 'Gravehook', 'lilin': 'Hexblood Athame', 'draugr': 'Barrowbrand',
          'frost': 'Rimebrand', 'moonhowl': 'Crescent Fang', 'bloodmaw': 'Gorecleaver', 'thornhide': 'Briarheart',
          'dawn': 'Solstice', 'gunwarden': 'Warden Sabre', 'arcanum': 'Glyphblade', 'nightblade': 'Nightkiss', 'bjorn': 'Karl\'s Greataxe'}
# Bjornheim names its five greataxes after the clan's ranks (Thrall, Karl, Housecarl, Jarl, High Jarl) instead of a tier prefix
TIER_NAMES = {'bjorn': ["Thrall's Axe", "Karl's Greataxe", "Housecarl's Greataxe", "Jarl's Greataxe", "High Jarl's Greataxe"]}
SET_NAME = {'vesper': 'Vesper', 'strigoi': 'Strigoi', 'lilin': 'Lilin', 'draugr': 'Draugr', 'frost': 'Frost',
            'moonhowl': 'Moonhowl', 'bloodmaw': 'Bloodmaw', 'thornhide': 'Thornhide', 'dawn': 'Dawn',
            'gunwarden': 'Gunwarden', 'arcanum': 'Arcanum', 'nightblade': 'Nightblade', 'bjorn': 'Bjornheim'}
REAGENT = {'strigoi': 'rotten_flesh', 'lilin': 'amethyst_shard', 'draugr': 'iron_ingot', 'moonhowl': 'noctis:spirit_pearl',
           'bloodmaw': 'noctis:spirit_quartz', 'thornhide': 'noctis:silverbloom', 'gunwarden': 'copper_ingot', 'arcanum': 'lapis_lazuli',
           'nightblade': 'ink_sac', 'bjorn': 'honeycomb'}
TIER_TITLE = ['Initiate', '', 'Ascendant', 'Exalted', 'Eternal']
GEMS = {'vesper': 'bloodstone', 'frost': 'moonsteel', 'dawn': 'sunstone'}
ROYAL = {'vesper': 'royal_garnet', 'frost': 'veil_silver', 'dawn': 'cinder_opal'}
TROPHY = {'vesper': 'vesper_heart', 'frost': 'fang_crown', 'dawn': 'dawn_sigil'}
SIGNATURE = {'vesper': ('crimson_scythe', 'Crimson Scythe'), 'frost': ('moonclaw', 'Moonclaw'), 'dawn': ('sunlance', 'Sunlance')}


def item(id, title, shape=None, handheld=False, sockets=0):
    """Item definition. Socketed gear layers one tinted gem model per filled socket."""
    lang['item.noctis.' + id] = title
    parent = 'minecraft:item/handheld' if handheld else 'minecraft:item/generated'
    put(A / 'models/item' / (id + '.json'), dict(parent=parent, textures=dict(layer0=no('item/' + id))))
    base = dict(type='minecraft:model', model=no('item/' + id))
    if not sockets:
        put(A / 'items' / (id + '.json'), dict(model=base))
        return
    models = [base]
    for i in range(sockets):
        mask = f'socket_{shape}_{i}'
        put(A / 'models/item' / (mask + ('_held' if handheld else '') + '.json'),
            dict(parent=parent, textures=dict(layer0=no('item/' + mask))))
        models.append(dict(
            type='minecraft:condition', property='minecraft:custom_model_data', index=i,
            on_true=dict(type='minecraft:model', model=no('item/' + mask + ('_held' if handheld else '')),
                         tints=[dict(type='minecraft:custom_model_data', index=i, default=-1)]),
            on_false=dict(type='minecraft:empty')))
    put(A / 'items' / (id + '.json'), dict(model=dict(type='minecraft:composite', models=models)))


def recipe(id, ingredients, count=1):
    put(D / 'recipe' / (id + '.json'), dict(
        type='minecraft:crafting_shapeless', category='misc',
        ingredients=[x if ':' in x else 'minecraft:' + x for x in ingredients],
        result=dict(id=no(id), count=count)))


# ------------------------------------------------------------------ worn armor
def box(u, v, w, h, d):
    """Texture rectangles of a cuboid: top, bottom, right, front, left, back."""
    return dict(top=(u + d, v, w, d), bottom=(u + d + w, v, w, d), right=(u, v + d, d, h),
                front=(u + d, v + d, w, h), left=(u + d + w, v + d, d, h), back=(u + d + w + d, v + d, w, h))


HEAD, TORSO, ARM, LEG = box(0, 0, 8, 8, 8), box(16, 16, 8, 12, 4), box(40, 16, 4, 12, 4), box(0, 16, 4, 12, 4)
SIDES = ('right', 'front', 'left', 'back')
# How each bloodline wears its kit: helmet shape, what the torso is made of, the chest motif,
# the shoulder piece, coat tails or skirts on the leg layer, and what the legs are.
STYLE = {
    'vesper':     dict(head='sallet', body='cloth', chest='cuirass', shoulder='point', tails='coat', legs='plate'),
    'strigoi':    dict(head='hood', ears=True, body='cloth', chest='ribs', shoulder='rags', tails='rags', legs='wrap'),
    'lilin':      dict(head='circlet', body='cloth', chest='eye', shoulder='collar', tails='robe', legs='cloth'),
    'draugr':     dict(head='greathelm', body='plate', chest='tabard', shoulder='spike', tails='tabard', legs='plate'),
    'frost':      dict(head='wolf', body='plate', chest='harness', shoulder='fur', tails='pelt', legs='plate'),
    'moonhowl':   dict(head='hood', ears=True, body='plate', chest='claw', shoulder='hood', tails=None, legs='plate'),
    'bloodmaw':   dict(head='horns', body='plate', chest='straps', shoulder='bone', tails='pelt', legs='plate'),
    'thornhide':  dict(head='antlers', body='plate', chest='slats', shoulder='leaf', tails='leaf', legs='slats'),
    'dawn':       dict(head='hat', body='cloth', chest='sun', shoulder='cape', tails='coat', legs='plate'),
    'gunwarden':  dict(head='tricorn', body='cloth', chest='bandolier', shoulder='cape', tails='coat', legs='plate'),
    'arcanum':    dict(head='cowl', body='cloth', chest='sash', shoulder='mantle', tails='robe', legs='cloth'),
    'nightblade': dict(head='mask', body='plate', chest='knives', shoulder=None, tails='sash', legs='plate'),
}


def px(im, x, y, col):
    if col is None:
        im.putpixel((x, y), (0, 0, 0, 0))
    else:
        im.putpixel((x, y), rgb(col) if isinstance(col, str) else col)


def face(im, rect, mat, rows=None, light=True):
    """Shade one cuboid face as a bevelled panel: lit top and left edge, shaded bottom and right."""
    x, y, w, h = rect
    r0, r1 = rows or (0, h)
    for j in range(r0, r1):
        for i in range(w):
            level = 3
            if j == r0 or i == 0:
                level = 4
            if j == r1 - 1 or i == w - 1:
                level = 2
            if j == r0 and i == 0 and light:
                level = 5
            if j == r1 - 1 and i == w - 1:
                level = 1
            px(im, x + i, y + j, mat[level])


def band(im, rect, row, mat, level=3, edge=True):
    """A horizontal strip across a face with a lit top line and a dark seam below."""
    x, y, w, h = rect
    for i in range(w):
        px(im, x + i, y + row, mat[level + 1 if i == 0 else level])
        if edge and row + 1 < h:
            px(im, x + i, y + row + 1, mat[1])


def column(im, rect, col, mat, rows, level=3):
    x, y, w, h = rect
    for j in range(*rows):
        px(im, x + col, y + j, mat[level + 1 if j == rows[0] else level])


def worn(s, tier):
    if s == 'bjorn':        # the Bjornheim Hold paints its own flat layers (tools/bjorn_gear.py)
        import bjorn_gear
        return bjorn_gear.worn(tier)
    st = STYLE[s]
    (plate, cloth, trim, stone), _ = kit(s, tier)
    plate, cloth, trim, stone = ramp(plate), ramp(cloth), ramp(trim), ramp(stone)
    bone = ramp('bone') if tier < 3 else trim
    body = cloth if st['body'] == 'cloth' else plate
    one = Image.new('RGBA', (64, 32))
    two = Image.new('RGBA', (64, 32))

    # ---- helmet
    h = st['head']
    for name in ('top',) + SIDES:
        rect = HEAD[name]
        x, y, w, hh = rect
        if h in ('hood', 'circlet', 'cowl', 'mask'):
            face(one, rect, cloth)
        elif h in ('hat', 'tricorn'):
            face(one, rect, cloth, rows=(0, hh if name == 'top' else 4))
        else:
            face(one, rect, plate)
        if name == 'top':
            if h == 'sallet' and tier >= 2:
                column(one, rect, 3, trim, (0, 8), 4)
                column(one, rect, 4, trim, (0, 8), 2)
            if h in ('hat', 'tricorn'):      # the crown and pinch of the hat
                for i in range(1, 7):
                    px(one, x + i, y + 1, cloth[2])
                    px(one, x + i, y + 6, cloth[2])
            if st.get('ears') or h in ('wolf', 'horns', 'antlers'):
                ear = plate if h in ('hood', 'wolf') and s != 'strigoi' else bone if h in ('horns', 'antlers') else cloth
                for i, j in [(0, 0), (1, 0), (0, 1), (7, 0), (6, 0), (7, 1)]:
                    px(one, x + i, y + j, ear[4 if i < 4 else 3])
            continue
        if h == 'sallet':
            band(one, rect, 3, trim)
            for i in range(w):
                px(one, x + i, y + 6, cloth[3])
                px(one, x + i, y + 7, cloth[2])
        elif h == 'greathelm':
            for j in (2, 5):
                for i in range(0, w, 3):
                    px(one, x + i + 1, y + j, trim[4])
            band(one, rect, 7, trim, 3, edge=False)
        elif h in ('hat', 'tricorn'):
            band(one, rect, 2, trim, 3, edge=False)
            for i in range(w):
                px(one, x + i, y + 3, cloth[4 if name == 'front' else 3])
        elif h == 'circlet':
            band(one, rect, 2, trim, 4, edge=False)
        elif h == 'cowl':
            band(one, rect, 6, trim, 3, edge=False)
        elif h == 'wolf':
            for i in range(w):
                px(one, x + i, y + 7, ramp('fur' if tier < 3 else 'snow')[3 + (i % 2)])
        if name == 'back' and h in ('hood', 'cowl', 'mask', 'circlet'):
            column(one, rect, 3, cloth, (0, 8), 2)
    fx, fy = HEAD['front'][:2]
    if h == 'sallet':          # eye slit, gilt brow and a gem at higher tiers
        for i in range(1, 7):
            px(one, fx + i, fy + 4, plate[0])
        for i in range(2, 6):
            px(one, fx + i, fy + 5, None)
        px(one, fx + 3, fy + 2, stone[4]); px(one, fx + 4, fy + 2, stone[3])
    elif h == 'greathelm':     # cross slit
        for i in range(1, 7):
            px(one, fx + i, fy + 3, plate[0])
        for j in range(3, 7):
            px(one, fx + 3, fy + j, plate[0]); px(one, fx + 4, fy + j, plate[0])
    elif h in ('hood', 'circlet', 'cowl', 'mask'):   # open face, framed by the hood
        top = 3 if h != 'cowl' else 2
        for j in range(top, 8):
            for i in range(1, 7):
                px(one, fx + i, fy + j, None)
        if h == 'circlet':
            px(one, fx + 3, fy + 2, stone[4]); px(one, fx + 4, fy + 2, stone[3])
        if h == 'cowl':
            px(one, fx + 3, fy + 1, stone[4]); px(one, fx + 4, fy + 1, stone[3])
        if h == 'mask':        # lower-face mask of the nightblade
            for j in range(5, 8):
                for i in range(1, 7):
                    px(one, fx + i, fy + j, plate[4 if j == 5 else 3 if i < 6 else 2])
            for i in range(1, 7):
                px(one, fx + i, fy + 7, trim[3])
        if st.get('ears') and s == 'moonhowl':
            for i in range(1, 7):
                px(one, fx + i, fy + 6, plate[3]); px(one, fx + i, fy + 7, plate[2])
    elif h == 'wolf':          # bone snout over the brow, eye holes, fangs
        for j in range(2, 7):
            px(one, fx + 3, fy + j, bone[4]); px(one, fx + 4, fy + j, bone[3])
        for i in (1, 2, 5, 6):
            px(one, fx + i, fy + 4, plate[0])
        for i in range(1, 7):
            if i not in (3, 4):
                px(one, fx + i, fy + 6, None); px(one, fx + i, fy + 5, plate[2])
        px(one, fx + 2, fy + 6, bone[4]); px(one, fx + 5, fy + 6, bone[3])
    elif h in ('horns', 'antlers'):   # open jaw with teeth, horns sweeping up the sides
        for i in range(1, 7):
            px(one, fx + i, fy + 4, plate[0]); px(one, fx + i, fy + 6, None); px(one, fx + i, fy + 7, None)
            px(one, fx + i, fy + 5, bone[4 - i % 2] if h == 'horns' else plate[2])
        if h == 'antlers':
            px(one, fx + 2, fy + 4, plate[3]); px(one, fx + 5, fy + 4, plate[3])
        for side in ('right', 'left'):
            x, y = HEAD[side][:2]
            for j in range(0, 5):
                px(one, x + 3, y + j, bone[4]); px(one, x + 4, y + j, bone[3 if j % 2 else 2])
            if h == 'antlers':
                px(one, x + 2, y + 1, bone[4]); px(one, x + 5, y + 2, bone[3])
    elif h in ('hat', 'tricorn'):
        px(one, fx + 3, fy + 2, stone[4]); px(one, fx + 4, fy + 2, stone[3])
        if h == 'tricorn':     # brass goggles on the brim
            for i in (1, 2, 5, 6):
                px(one, fx + i, fy + 3, stone[4 if i in (1, 5) else 3])
            for i in (0, 3, 4, 7):
                px(one, fx + i, fy + 3, plate[4])
    if tier >= 3 and h not in ('hat', 'tricorn'):   # exalted: a glowing crown line
        tx, ty = HEAD['top'][:2]
        for i in range(8):
            px(one, tx + i, ty + 7, stone[4 if i % 3 == 0 else 2])

    # ---- chestplate: torso
    for name in SIDES:
        rect = TORSO[name]
        face(one, rect, body)
        if st['body'] == 'cloth' and st['chest'] not in ('eye', 'sash'):
            band(one, rect, 8, trim, 3)            # belt
        elif st['body'] == 'plate':
            band(one, rect, 9, cloth if s != 'nightblade' else trim, 3)
    bx, by, bw, bh = TORSO['front']
    kx, ky = TORSO['back'][:2]
    c = st['chest']
    if c == 'cuirass':         # plate cuirass between coat lapels, standing collar, brooch
        for j in range(1, 8):
            for i in range(2, 6):
                px(one, bx + i, by + j, plate[5 if (i == 2 and j < 3) else 4 if i == 2 or j == 1 else 3 if i < 5 else 2])
        for j in range(0, 8):
            px(one, bx + 1, by + j, cloth[4]); px(one, bx + 6, by + j, cloth[3])
        for i in range(8):
            px(one, bx + i, by, cloth[5 if i < 3 else 4])
        px(one, bx + 3, by + 1, stone[4]); px(one, bx + 4, by + 1, stone[3])
        for j in (4, 6):
            px(one, bx + 3, by + j, trim[4]); px(one, bx + 4, by + j, trim[3])
        for j in range(10, 12):                  # split tails at the back
            px(one, kx + 3, ky + j, None); px(one, kx + 4, ky + j, None)
    elif c == 'ribs':
        for j in range(1, 8):
            for i in range(1, 7):
                if j % 2:
                    px(one, bx + i, by + j, plate[4 if i < 4 else 3])
            px(one, bx + 3, by + j, trim[3]); px(one, bx + 4, by + j, trim[2])
        for x0 in (bx, kx):
            for i in range(0, 8, 2):
                px(one, x0 + i, by + 11, None)
    elif c == 'eye':
        for j in range(1, 7):
            for i in range(2, 6):
                px(one, bx + i, by + j, plate[4 if i < 4 else 3])
        for i in range(2, 6):
            px(one, bx + i, by + 3, trim[4])
            px(one, bx + i, by + 5, trim[3])
        px(one, bx + 3, by + 4, stone[4]); px(one, bx + 4, by + 4, stone[3])
        band(one, TORSO['front'], 8, trim, 3)
    elif c == 'tabard':
        for x0 in (bx, kx):
            for j in range(1, 12):
                for i in (3, 4):
                    px(one, x0 + i, by + j, cloth[4 if i == 3 else 3])
        for i, j in [(1, 2), (6, 2), (1, 6), (6, 6)]:
            px(one, bx + i, by + j, trim[4])
    elif c == 'harness':       # Y straps to a buckle
        for k in range(4):
            px(one, bx + k, by + k, trim[3]); px(one, bx + 7 - k, by + k, trim[2])
        for j in range(4, 9):
            px(one, bx + 3, by + j, trim[3]); px(one, bx + 4, by + j, trim[2])
        px(one, bx + 3, by + 5, stone[4]); px(one, bx + 4, by + 5, stone[3])
    elif c == 'claw':
        for k in range(3):
            for j in range(2, 7):
                px(one, bx + 1 + k * 2 + (j - 2) // 3, by + j, stone[4 - k % 2])
    elif c == 'straps':        # crossed straps with chain links and gore
        for k in range(8):
            px(one, bx + k, by + 1 + k, cloth[3]); px(one, bx + 7 - k, by + 1 + k, cloth[2])
        px(one, bx + 2, by + 5, stone[3]); px(one, bx + 5, by + 2, stone[2])
        for i in range(0, 8, 2):
            px(one, bx + i, by + 9, trim[4]); px(one, bx + i + 1, by + 9, trim[2])
    elif c == 'slats':
        for x0 in (bx, kx):
            for i in range(0, 8, 2):
                for j in range(0, 9):
                    px(one, x0 + i + 1, by + j, plate[2])
            for k in range(8):
                px(one, x0 + k, by + 2 + k // 2 * 2 - (k % 2), cloth[4])
    elif c == 'sun':
        for i, j in [(3, 2), (4, 2), (2, 3), (5, 3), (2, 4), (5, 4), (3, 5), (4, 5)]:
            px(one, bx + i, by + j, trim[4 if i < 4 else 3])
        for i, j, l in [(3, 3, 5), (4, 3, 4), (3, 4, 3), (4, 4, 2)]:
            px(one, bx + i, by + j, stone[l])
        for x0 in (bx, kx):
            px(one, x0 + 3, by + 11, None); px(one, x0 + 4, by + 11, None)
    elif c == 'bandolier':
        for k in range(10):
            i, j = k * 7 // 9, 1 + k
            px(one, bx + i, by + j, trim[2]);
            if k % 2:
                px(one, bx + i, by + j - 1, plate[4])
        for j in (3, 5, 7):
            px(one, bx + 6, by + j, plate[4])
    elif c == 'sash':
        for x0 in (bx, kx):
            for j in range(0, 12):
                px(one, x0 + 3, by + j, trim[4]); px(one, x0 + 4, by + j, trim[3])
                if j % 3 == 1:
                    px(one, x0 + 3, by + j, stone[3])
        for i in (1, 2, 5, 6):        # brass clasps either side of the sash
            px(one, bx + i, by + 2, plate[4 if i < 4 else 3])
    elif c == 'knives':
        for k in range(6):
            px(one, bx + 1 + k, by + 1 + k, cloth[4])
        for i, j in [(1, 1), (3, 3), (5, 5)]:
            px(one, bx + i, by + j - 1, trim[4]); px(one, bx + i + 1, by + j - 1, plate[5])
        band(one, TORSO['front'], 9, trim, 3)
    if tier >= 2 and c not in ('cuirass', 'sun', 'eye'):
        px(one, bx + 3, by + 3, stone[4]); px(one, bx + 4, by + 3, stone[3])
    if tier >= 3:              # exalted: a glowing gem seam along the collar
        for x0 in (bx, kx):
            for i in range(1, 7):
                px(one, x0 + i, by, stone[4 if i < 4 else 3])
    top = TORSO['top']
    face(one, top, body)

    # ---- chestplate: arms with shoulder pieces
    sh = st['shoulder']
    for name in ('top',) + SIDES:
        rect = ARM[name]
        x, y, w, hh = rect
        if name == 'top':
            face(one, rect, plate if sh in ('point', 'spike', 'bone') else cloth if sh else body)
            if tier >= 2:
                px(one, x + 1, y + 1, trim[4]); px(one, x + 2, y + 2, trim[2])
            continue
        sleeve = cloth if st['body'] == 'cloth' else plate
        face(one, rect, sleeve, rows=(0, 10))
        band(one, rect, 9, trim, 3, edge=False)      # cuff
        if sh in ('point', 'spike', 'bone'):
            face(one, rect, plate, rows=(0, 4))
            band(one, rect, 3, trim if sh != 'bone' else bone, 3, edge=False)
            if sh == 'spike' and name == 'right':
                px(one, x + 1, y + 0, trim[5]); px(one, x + 2, y + 0, trim[4])
            if sh == 'bone' and name in ('right', 'front'):
                px(one, x + 1, y + 1, bone[5]); px(one, x + 2, y + 2, bone[3])
            if tier >= 2:
                px(one, x + 1, y + 1, trim[5])
        elif sh in ('fur', 'leaf', 'rags', 'hood', 'cape', 'collar', 'mantle'):
            mat = ramp('fur' if tier < 3 else 'snow') if sh == 'fur' else trim if sh == 'mantle' else cloth
            for j in range(0, 5):
                for i in range(w):
                    if j < 4 or (i + (sh in ('fur', 'leaf', 'rags'))) % 2:
                        px(one, x + i, y + j, mat[(4 if j == 0 else 3) - (i == w - 1)])
            if sh in ('cape', 'mantle'):
                band(one, rect, 4, trim if sh == 'cape' else stone, 3, edge=False)
            if sh == 'fur' and name in ('front', 'right'):
                px(one, x + 1, y + 5, bone[4])     # hanging fang
    # ---- boots (first layer, lower legs)
    for name in SIDES:
        rect = LEG[name]
        x, y, w, hh = rect
        boot = plate if st['legs'] in ('plate',) and s not in ('dawn', 'gunwarden', 'vesper') else cloth if s in ('strigoi', 'lilin', 'arcanum', 'moonhowl') else plate if s == 'vesper' else ramp('leather') if tier < 3 else cloth
        face(one, rect, boot, rows=(6, 12))
        band(one, rect, 6, trim, 3, edge=False)       # cuff
        for i in range(w):
            px(one, x + i, y + 11, boot[1])
        if s == 'frost':
            for i in range(w):
                px(one, x + i, y + 6, ramp('fur' if tier < 3 else 'snow')[3 + i % 2])
        if s in ('strigoi', 'thornhide'):
            for j in range(7, 11, 2):
                for i in range(w):
                    px(one, x + i, y + j, (cloth if s == 'strigoi' else plate)[2])
        if name == 'front' and tier >= 2:
            px(one, x + 1, y + 8, stone[4]); px(one, x + 2, y + 8, stone[3])

    # ---- leggings: hips on the torso, legs, coat tails or skirts
    for name in SIDES:
        rect = TORSO[name]
        face(two, rect, body if st['legs'] != 'plate' else plate, rows=(7, 12))
        band(two, rect, 7, trim, 3)
    bx, by = TORSO['front'][:2]
    px(two, bx + 3, by + 7, stone[4]); px(two, bx + 4, by + 7, stone[3])
    tails = st['tails']
    for name in SIDES:
        rect = LEG[name]
        x, y, w, hh = rect
        legs = {'plate': plate, 'cloth': cloth, 'wrap': cloth, 'slats': plate}[st['legs']]
        face(two, rect, legs, rows=(0, 10))
        if st['legs'] == 'wrap':
            for j in range(1, 10, 2):
                for i in range(w):
                    px(two, x + i, y + j + (i % 2), bone[3])
        if st['legs'] == 'slats':
            for i in range(1, w, 2):
                for j in range(0, 10):
                    px(two, x + i, y + j, plate[2])
            for j in range(2, 10, 3):
                for i in range(w):
                    px(two, x + i, y + j, cloth[4])
        if name == 'front' and st['legs'] == 'plate':
            column(two, rect, 1, legs, (1, 5), 4)
            px(two, x + 1, y + 5, trim[4]); px(two, x + 2, y + 5, trim[3])   # knee
        if tails in ('coat', 'robe') and name in ('right', 'back', 'left'):
            mat = cloth
            for j in range(0, 9 if tails == 'coat' else 10):
                for i in range(w):
                    px(two, x + i, y + j, mat[4 if j == 0 else 3 if i < w - 1 else 2])
            band(two, rect, 0, trim, 3, edge=False)
        if tails == 'robe' and name == 'front':
            for j in range(0, 10):
                px(two, x + 0, y + j, cloth[3]); px(two, x + 3, y + j, cloth[2])
        if tails in ('rags', 'pelt', 'leaf') and name in SIDES:
            mat = ramp('fur' if tier < 3 else 'snow') if tails == 'pelt' and s == 'frost' else cloth
            for j in range(0, 4):
                for i in range(w):
                    if j < 3 or (i + j) % 2:
                        px(two, x + i, y + j, mat[(4 if j == 0 else 3) - (i == w - 1)])
        if tails == 'tabard' and name in ('front', 'back'):
            for j in range(0, 7):
                px(two, x + (3 if name == 'front' else 0), y + j, cloth[3])
        if tails == 'sash' and name == 'right':
            for j in range(0, 5):
                px(two, x + 1, y + j, trim[4]); px(two, x + 2, y + j, trim[3])
    return one, two


for s in SETS_ALL:
    lead = LEAD[PACT_OF[s]]
    mineral = no(GEMS[lead])
    for tier, prefix in enumerate(TIERS):
        name = prefix + s
        one, two = worn(s, tier)
        for layer, im in [('humanoid', one), ('humanoid_leggings', two)]:
            p = TEX / 'entity/equipment' / layer / (name + '.png')
            p.parent.mkdir(parents=True, exist_ok=True)
            im.save(p)
        put(A / 'equipment' / (name + '.json'), dict(layers={k: [dict(texture=no(name))] for k in ['humanoid', 'humanoid_leggings']}))
        sockets = 1 if tier < 2 else 2 if tier < 4 else 3
        for part in PARTS:
            if part == 'blade' and s not in BLADES:
                continue        # a set whose blade family is authored elsewhere (the Bjornheim greataxes) and not registered yet
            id = name + '_' + part
            base = BLADES[s] if part == 'blade' else SET_NAME[s] + ' ' + part.title()
            item(id, TIER_NAMES[s][tier] if part == 'blade' and s in TIER_NAMES else (TIER_TITLE[tier] + ' ' + base).strip(), s + '_' + part, part == 'blade', sockets)
            lower = TIERS[tier - 1] + s + '_' + part if tier else None
            iron = ('iron_axe' if s == 'bjorn' else 'iron_sword') if part == 'blade' else 'iron_' + part
            if tier == 0 and s not in CLANS:
                recipe(id, [mineral, iron, REAGENT[s]])
            # Adept to Eternal are smithing-table upgrades written by tools/ores.py (recipe/smithing/).
for clan in CLANS:
    id, title = SIGNATURE[clan]
    item(id, title, id, True, 3)
    recipe(id, [no(clan + '_blade'), no(TROPHY[clan]), no('ichor'), no(GEMS[clan]), no(GEMS[clan])])

# ------------------------------------------------------------------ runes and materials
for id, title in [('gehenite_ingot', 'Gehenite Ingot'), ('eclipse_shard', 'Eclipse Shard'),
                  ('primordial_core', 'Primordial Core'), ('blank_rune', 'Blank Rune')]:
    item(id, title)
for name in GLYPH:
    item('rune_' + name, 'Rune of ' + name.title())
recipe('gehenite_ingot', [no('royal_garnet'), no('veil_silver'), no('cinder_opal'), 'netherite_scrap', no('ichor')], 2)
recipe('blank_rune', ['smooth_stone', 'amethyst_shard', no('ichor')], 4)
for name, extra in {
    'vitae': ['glistering_melon_slice'], 'fang': ['flint', 'bone'], 'aegis': ['iron_block'],
    'gale': ['feather', 'sugar'], 'leech': [no('blood_vial'), 'spider_eye'], 'ember': ['blaze_powder'],
    'rime': ['packed_ice'], 'thorn': ['cactus', 'sweet_berries'], 'umbra': ['ender_pearl'],
    'haste': ['sugar', 'redstone'], 'ward': ['obsidian', 'lapis_lazuli'], 'fortune': ['emerald'],
    'sanguis': [no('bloodstone'), no('bloodstone'), no('ichor')],
    'lupus': [no('moonsteel'), no('moonsteel'), no('ichor')],
    'sol': [no('sunstone'), no('sunstone'), no('ichor')],
}.items():
    recipe('rune_' + name, [no('blank_rune')] + extra)

# ------------------------------------------------------------------ runeforge
lang['block.noctis.runeforge'] = 'Runeforge'
put(A / 'blockstates/runeforge.json', dict(variants={'': dict(model=no('block/runeforge'))}))
put(A / 'models/block/runeforge.json', dict(parent='minecraft:block/cube_bottom_top', textures=dict(
    top=no('block/runeforge_top'), side=no('block/runeforge_side'), bottom=no('block/gloom_bricks'))))
put(A / 'items/runeforge.json', dict(model=dict(type='minecraft:model', model=no('block/runeforge'))))
put(D / 'loot_table/blocks/runeforge.json', dict(type='minecraft:block', pools=[dict(
    rolls=1, entries=[dict(type='minecraft:item', name=no('runeforge'))],
    conditions=[dict(condition='minecraft:survives_explosion')])]))
recipe('runeforge', ['obsidian', 'obsidian', 'amethyst_block', 'smithing_table', no('ichor')])
for tag in ['mineable/pickaxe', 'needs_iron_tool']:
    p = RES / 'data/minecraft/tags/block' / (tag + '.json')
    v = json.loads(p.read_text())
    v['values'] = list(dict.fromkeys(v['values'] + [no('runeforge')]))
    put(p, v)

for l in ['en_us', 'pt_br']:
    put(A / 'lang' / (l + '.json'), lang)
print('arsenal ok')
