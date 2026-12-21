"""Data of the realm ores (docs/ORES.md): loot, models, tags, smelting, language and the documentation table.

    python tools/realm_ores.py            write everything (idempotent); also fills the smelting gaps of the older realm gem ores
    python tools/realm_ores.py --doc      only rewrite docs/ORES.md

Source of truth: the `new Ore(...)` table of src/main/java/br/noctis/RealmOres.java (hardness, resistance, experience, light, sound) for
properties, and DROPS / TIER below for what an ore gives and which tool opens it.  Worldgen is written by tools/gehena_world.py and
tools/limiar_world.py (their ore features); this tool only reads the written features to put the numbers in the documentation.
Textures: tools/tex_realm_ores2.py (the vanilla ore vein on the realm rock).

Drop rules (same shape as the vanilla ore tables): the ore itself under Silk Touch; otherwise `item` x `count` through the vanilla Fortune
formula (`ore_drops`, or `uniform_bonus_count` for redstone and lapis, as vanilla); then each `extra` is its own pool, never under Silk Touch,
with a flat chance or a Fortune table (chance at levels 0 to 3), or an unconditional `n` of nuggets.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / 'src/main/resources'
A = RES / 'assets/noctis'
D = RES / 'data/noctis'
W = D / 'worldgen'
JAVA = ROOT / 'src/main/java/br/noctis/RealmOres.java'


def put(p, v):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(v, indent=2) + '\n', encoding='utf-8')


def read(p):
    return json.loads(p.read_text(encoding='utf-8'))


def table():
    rows = []
    for m in re.finditer(r'new Ore\("(\w+)", "(\w+)", "(\w+)", ([\d.]+)f, ([\d.]+)f, (\d+), (\d+), (\d+), "(\w+)", (true|false)\)', JAVA.read_text(encoding='utf-8')):
        i, realm, fam, hard, blast, xl, xh, light, sound, rs = m.groups()
        rows.append(dict(id=i, realm=realm, family=fam, hard=float(hard), blast=float(blast), xp=(int(xl), int(xh)), light=int(light), sound=sound,
                         redstone=rs == 'true'))
    return rows


ORES = table()
BY = {o['id']: o for o in ORES}
GLOWS = {'abyssal_coal_ore', 'abyssal_gold_ore', 'abyssal_redstone_ore', 'abyssal_lapis_ore', 'abyssal_diamond_ore', 'abyssal_emerald_ore',
         'spirit_iron_ore', 'moonlit_redstone_ore', 'silverroot_lapis_ore', 'silverroot_diamond_ore', 'cliff_emerald_ore',
         'gloam_moonsteel_ore', 'gloam_sunstone_ore'}

# ---------------------------------------------------------------- what each ore gives
# item, count (lo, hi), formula, extras.  extra: (item, count, chance) chance is a float, a 4-list (Fortune 0 to 3) or None for always
ORE_DROPS = 'minecraft:ore_drops'
UNIFORM = 'minecraft:uniform_bonus_count'
FORT = lambda b, step: [round(b + step * i, 2) for i in range(4)]
DROPS = {
    # Gehena: richer per block, rarer per chunk, one tool tier up where the vanilla ore would be too easy at level 55.
    'abyssal_coal_ore': ('minecraft:coal', (2, 3), ORE_DROPS, [('noctis:saltpetre', (1, 1), FORT(.12, .03))]),
    'abyssal_copper_ore': ('minecraft:raw_copper', (3, 5), ORE_DROPS, []),
    'abyssal_iron_ore': ('minecraft:raw_iron', (1, 2), ORE_DROPS, []),
    'abyssal_gold_ore': ('minecraft:raw_gold', (1, 1), ORE_DROPS, [('minecraft:gold_nugget', (2, 5), None)]),
    'abyssal_redstone_ore': ('minecraft:redstone', (5, 7), UNIFORM, []),
    'abyssal_lapis_ore': ('minecraft:lapis_lazuli', (6, 11), UNIFORM, []),
    'abyssal_diamond_ore': ('minecraft:diamond', (1, 1), ORE_DROPS, [('noctis:umbral_quartz', (1, 1), FORT(.10, .04))]),
    'abyssal_emerald_ore': ('minecraft:emerald', (1, 2), ORE_DROPS, []),
    # Limiar: the vanilla yield plus a twist of the realm.
    'gloam_coal_ore': ('minecraft:coal', (1, 1), ORE_DROPS, [('noctis:silver_nugget', (1, 1), FORT(.10, .03))]),
    'gloam_copper_ore': ('minecraft:raw_copper', (2, 5), ORE_DROPS, []),
    # the two metals of the Limiar that are not vanilla twins: their own raw lumps (docs/GEAR.md), smelted by tools/gear.py into spirit iron and frostgold ingots
    'spirit_iron_ore': ('noctis:raw_spirit_iron', (1, 1), ORE_DROPS, [('noctis:moonsteel_nugget', (1, 1), FORT(.12, .03))]),
    'frostgold_ore': ('noctis:raw_frostgold', (1, 1), ORE_DROPS, [('noctis:frostgold_nugget', (1, 2), None), ('noctis:silver_nugget', (1, 1), FORT(.18, .04))]),
    'moonlit_redstone_ore': ('minecraft:redstone', (4, 6), UNIFORM, [('minecraft:glowstone_dust', (1, 1), FORT(.10, .04))]),
    'silverroot_lapis_ore': ('minecraft:lapis_lazuli', (5, 9), UNIFORM, [('minecraft:amethyst_shard', (1, 1), FORT(.12, .04))]),
    'silverroot_diamond_ore': ('minecraft:diamond', (1, 1), ORE_DROPS, [('noctis:spirit_quartz', (1, 1), FORT(.15, .04))]),
    'cliff_emerald_ore': ('minecraft:emerald', (1, 1), ORE_DROPS, [('noctis:mirror_silver', (1, 1), FORT(.10, .04))]),
    'gloam_bloodstone_ore': ('noctis:bloodstone', (1, 1), ORE_DROPS, []),
    'gloam_moonsteel_ore': ('noctis:raw_moonsteel', (1, 1), ORE_DROPS, []),
    'gloam_sunstone_ore': ('noctis:sunstone', (1, 1), ORE_DROPS, []),
}
# the older realm gem ores keep their drops (their tables are written by ores.py / gehena_ground.py); only smelting gaps are filled for them
OLD_REALM = {'hemolite_ore': 'noctis:hemolite', 'umbral_quartz_ore': 'noctis:umbral_quartz', 'spirit_quartz_ore': 'noctis:spirit_quartz',
             'mirror_silver_ore': 'noctis:mirror_silver'}

TIER = {'abyssal_coal_ore': 'stone', 'abyssal_copper_ore': 'iron', 'abyssal_iron_ore': 'iron', 'abyssal_gold_ore': 'diamond',
        'abyssal_redstone_ore': 'diamond', 'abyssal_lapis_ore': 'iron', 'abyssal_diamond_ore': 'diamond', 'abyssal_emerald_ore': 'diamond',
        'gloam_coal_ore': 'wood', 'gloam_copper_ore': 'stone', 'spirit_iron_ore': 'stone', 'frostgold_ore': 'iron', 'moonlit_redstone_ore': 'iron',
        'silverroot_lapis_ore': 'stone', 'silverroot_diamond_ore': 'iron', 'cliff_emerald_ore': 'iron', 'gloam_bloodstone_ore': 'iron',
        'gloam_moonsteel_ore': 'stone', 'gloam_sunstone_ore': 'iron'}

NAMES = {
    'abyssal_coal_ore': ('Abyssal Coal Ore', 'Minério de Carvão Abissal'),
    'abyssal_copper_ore': ('Abyssal Copper Ore', 'Minério de Cobre Abissal'),
    'abyssal_iron_ore': ('Abyssal Iron Ore', 'Minério de Ferro Abissal'),
    'abyssal_gold_ore': ('Abyssal Gold Ore', 'Minério de Ouro Abissal'),
    'abyssal_redstone_ore': ('Abyssal Redstone Ore', 'Minério de Redstone Abissal'),
    'abyssal_lapis_ore': ('Abyssal Lapis Ore', 'Minério de Lápis-lazúli Abissal'),
    'abyssal_diamond_ore': ('Abyssal Diamond Ore', 'Minério de Diamante Abissal'),
    'abyssal_emerald_ore': ('Abyssal Emerald Ore', 'Minério de Esmeralda Abissal'),
    'gloam_coal_ore': ('Gloam Coal Ore', 'Minério de Carvão Sombrio'),
    'gloam_copper_ore': ('Gloam Copper Ore', 'Minério de Cobre Sombrio'),
    'spirit_iron_ore': ('Spirit Iron Ore', 'Minério de Ferro-Espírito'),
    'frostgold_ore': ('Frostgold Ore', 'Minério de Ouro-Geada'),
    'moonlit_redstone_ore': ('Moonlit Redstone Ore', 'Minério de Redstone Enluarado'),
    'silverroot_lapis_ore': ('Silverroot Lapis Ore', 'Minério de Lápis de Raiz-Prata'),
    'silverroot_diamond_ore': ('Silverroot Diamond Ore', 'Minério de Diamante de Raiz-Prata'),
    'cliff_emerald_ore': ('Cliff Emerald Ore', 'Minério de Esmeralda dos Penhascos'),
    'gloam_bloodstone_ore': ('Gloam Bloodstone Ore', 'Minério de Pedra de Sangue Sombrio'),
    'gloam_moonsteel_ore': ('Gloam Moonsteel Ore', 'Minério de Aço-lunar Sombrio'),
    'gloam_sunstone_ore': ('Gloam Sunstone Ore', 'Minério de Pedra-solar Sombrio'),
}

# smelting: family -> (result, experience)
SMELT = {'coal': ('minecraft:coal', .1), 'copper': ('minecraft:copper_ingot', .7), 'iron': ('minecraft:iron_ingot', .7), 'gold': ('minecraft:gold_ingot', 1.0),
         'redstone': ('minecraft:redstone', .7), 'lapis': ('minecraft:lapis_lazuli', .2), 'diamond': ('minecraft:diamond', 1.0),
         'emerald': ('minecraft:emerald', 1.0), 'bloodstone': ('noctis:bloodstone', 1.0), 'moonsteel': ('noctis:moonsteel', .7),
         'sunstone': ('noctis:sunstone', 1.0)}
OWN_SMELT = {'spirit_iron_ore', 'frostgold_ore'}
VANILLA_FAMILY = {'coal', 'copper', 'iron', 'gold', 'redstone', 'lapis', 'diamond', 'emerald'}

SILK = {'condition': 'minecraft:match_tool', 'predicate': {'predicates': {'minecraft:enchantments': [
    {'enchantments': 'minecraft:silk_touch', 'levels': {'min': 1}}]}}}


# ---------------------------------------------------------------- loot
def count_fn(lo, hi):
    return {'function': 'minecraft:set_count', 'count': {'type': 'minecraft:uniform', 'min': float(lo), 'max': float(hi)}, 'add': False} if lo != hi \
        else {'function': 'minecraft:set_count', 'count': float(lo), 'add': False}


def loot(oid):
    item, (lo, hi), formula, extras = DROPS[oid]
    main_fns = []
    if (lo, hi) != (1, 1):
        main_fns.append(count_fn(lo, hi))
    bonus = {'function': 'minecraft:apply_bonus', 'enchantment': 'minecraft:fortune', 'formula': formula}
    if formula == UNIFORM:
        bonus['parameters'] = {'bonusMultiplier': 1}
    main_fns += [bonus, {'function': 'minecraft:explosion_decay'}]
    pools = [{'rolls': 1.0, 'bonus_rolls': 0.0, 'entries': [{'type': 'minecraft:alternatives', 'children': [
        {'type': 'minecraft:item', 'name': 'noctis:' + oid, 'conditions': [SILK]},
        {'type': 'minecraft:item', 'name': item, 'functions': main_fns}]}]}]
    for eitem, (elo, ehi), chance in extras:
        conds = [{'condition': 'minecraft:inverted', 'term': SILK}, {'condition': 'minecraft:survives_explosion'}]
        if isinstance(chance, list):
            conds.append({'condition': 'minecraft:table_bonus', 'enchantment': 'minecraft:fortune', 'chances': chance})
        elif chance is not None:
            conds.append({'condition': 'minecraft:random_chance', 'chance': chance})
        entry = {'type': 'minecraft:item', 'name': eitem}
        if (elo, ehi) != (1, 1):
            entry['functions'] = [count_fn(elo, ehi)]
        pools.append({'rolls': 1.0, 'bonus_rolls': 0.0, 'conditions': conds, 'entries': [entry]})
    return {'type': 'minecraft:block', 'pools': pools, 'random_sequence': 'noctis:blocks/' + oid}


# ---------------------------------------------------------------- models
def model(oid, lit=False):
    """The block model; `lit` (redstone ores, lit=true) uses the brighter `<ore>_on` faces whose glow layer holds every ore pixel."""
    tex = oid + ('_on' if lit else '')
    if oid not in GLOWS and not lit:
        return {'parent': 'minecraft:block/cube_all', 'textures': {'all': f'noctis:block/{oid}'}}
    faces = ('down', 'up', 'north', 'south', 'west', 'east')
    t = {'particle': f'noctis:block/{tex}'}
    for f in faces:
        t['f_' + f] = f'noctis:block/{tex}'
        t['g_' + f] = f'noctis:block/{tex}_glow'
    cube = lambda k, **extra: dict({'from': [0, 0, 0], 'to': [16, 16, 16]}, **extra,
                                   faces={f: {'texture': f'#{k}_{f}', 'cullface': f} for f in faces})
    return {'parent': 'minecraft:block/block', 'textures': t,
            'elements': [cube('f'), cube('g', shade=False, light_emission=15)], 'render_type': 'minecraft:cutout'}


def blockstate(oid):
    m = {'model': f'noctis:block/{oid}'}
    if BY[oid]['redstone']:
        return {'variants': {'lit=false': m, 'lit=true': {'model': f'noctis:block/{oid}_on'}}}
    return {'variants': {'': m}}


# ---------------------------------------------------------------- tags
def merge_tag(path, values):
    j = read(path) if path.exists() else {'replace': False, 'values': []}
    have = j['values']
    for v in values:
        if v not in have:
            have.append(v)
    put(path, j)


def tags():
    ids = [o['id'] for o in ORES]
    n = lambda i: 'noctis:' + i
    merge_tag(RES / 'data/minecraft/tags/block/mineable/pickaxe.json', [n(i) for i in ids])
    for tier in ('stone', 'iron', 'diamond'):
        path = RES / f'data/minecraft/tags/block/needs_{tier}_tool.json'
        j = read(path)
        j['values'] = [v for v in j['values'] if not (isinstance(v, str) and v[len('noctis:'):] in TIER and TIER[v[len('noctis:'):]] != tier)]  # an older tier of the same ore goes
        put(path, j)
        merge_tag(path, [n(i) for i in ids if TIER[i] == tier])
    fams = {}
    for o in ORES:
        fams.setdefault(o['family'], []).append(o['id'])
    for fam, group in fams.items():
        if fam in VANILLA_FAMILY:
            for kind in ('block', 'item'):
                merge_tag(RES / f'data/minecraft/tags/{kind}/{fam}_ores.json', [n(i) for i in group])
        for kind in ('block', 'item'):
            merge_tag(RES / f'data/c/tags/{kind}/ores/{fam}.json', [n(i) for i in group])
            merge_tag(RES / f'data/c/tags/{kind}/ores.json', [f'#c:ores/{fam}'])
    # the older realm gem ores were never in a c:ores tag
    for oid, drop in OLD_REALM.items():
        fam = oid[:-4]
        for kind in ('block', 'item'):
            merge_tag(RES / f'data/c/tags/{kind}/ores/{fam}.json', [n(oid)])
            merge_tag(RES / f'data/c/tags/{kind}/ores.json', [f'#c:ores/{fam}'])
    for kind in ('block', 'item'):
        merge_tag(RES / f'data/c/tags/{kind}/ores_in_ground/deepslate.json', [n(i) for i in ids if BY[i]['realm'] == 'gehena'] + [n('hemolite_ore'), n('umbral_quartz_ore')])
        merge_tag(RES / f'data/c/tags/{kind}/ores_in_ground/stone.json', [n(i) for i in ids if BY[i]['realm'] == 'limiar'] + [n('spirit_quartz_ore'), n('mirror_silver_ore')])


# ---------------------------------------------------------------- recipes
def smelting():
    pairs = {o['id']: SMELT[o['family']] for o in ORES if o['id'] not in OWN_SMELT}  # spirit iron and frostgold smelt into their own ingots (tools/gear.py)
    pairs.update({k: (v, 1.0 if 'quartz' not in v else .8) for k, v in OLD_REALM.items()})
    for oid, (res, xp) in pairs.items():
        short = res.split(':')[1]
        for kind, cook in (('smelting', 200), ('blasting', 100)):
            put(D / 'recipe/smelting' / f'{short}_from_{kind}_{oid}.json', {
                'type': 'minecraft:' + kind, 'category': 'misc', 'cookingtime': cook, 'experience': xp, 'group': short,
                'ingredient': 'noctis:' + oid, 'result': {'id': res}})


# ---------------------------------------------------------------- lang
def lang():
    for i, code in enumerate(('en_us', 'pt_br')):
        p = A / 'lang' / f'{code}.json'
        d = json.loads(p.read_text(encoding='utf-8'))
        for oid, names in NAMES.items():
            d[f'block.noctis.{oid}'] = names[i]
        out = json.dumps(dict(sorted(d.items())), indent=2, ensure_ascii=False).replace('\n', '\r\n') + '\r\n'
        with open(p, 'w', encoding='utf-8', newline='') as f:
            f.write(out)


# ---------------------------------------------------------------- docs
def features():
    """ore id -> list of (placed name, count or rarity, size, discard, height text, where) read from the written worldgen."""
    out = {}
    for pf in sorted((W / 'placed_feature').rglob('*.json')):
        j = read(pf)
        cname = j['feature'].split(':')[1]
        cfp = W / 'configured_feature' / (cname + '.json')
        if not cfp.exists():
            continue
        cf = read(cfp)
        if cf.get('type') != 'minecraft:ore':
            continue
        cfg = cf['config']
        names = {t['state']['Name'].split(':')[1] for t in cfg['targets'] if t['state']['Name'].startswith('noctis:')}
        h = cnt = None
        for pl in j['placement']:
            if pl['type'] == 'minecraft:count':
                cnt = str(pl['count'])
            if pl['type'] == 'minecraft:rarity_filter':
                cnt = f"1 in {pl['chance']}"
            if pl['type'] == 'minecraft:random_offset' and isinstance(pl.get('y_spread'), dict):
                ys = pl['y_spread']
                h = f"under the surface: {-ys['max_inclusive']} to {-ys['min_inclusive']} blocks"
            if pl['type'] == 'minecraft:height_range':
                hh = pl['height']
                lo, hi = hh['min_inclusive'], hh['max_inclusive']
                f = lambda a: (f"{a['absolute']}" if 'absolute' in a else f"bottom{a['above_bottom']:+d}" if 'above_bottom' in a else f"top{-a['below_top']:+d}")
                h = f"{hh['type'].split(':')[1]} {f(lo)} to {f(hi)}"
        for nm in names:
            out.setdefault(nm, []).append((pf.stem, cnt, cfg['size'], cfg['discard_chance_on_air_exposure'], h))
    return out


def feature_biomes():
    """placed feature id -> sorted list of biomes (all of a realm collapses to 'every <realm> biome')."""
    out = {}
    for f in (W / 'biome').glob('*.json'):
        for step in read(f).get('features', []):
            for x in step:
                out.setdefault(x, set()).add(f.stem)
    return out


def doc():
    feats = features()
    drop_txt = {}
    for oid, (item, (lo, hi), formula, extras) in DROPS.items():
        s = f"{lo}-{hi} " if lo != hi else (f"{lo} " if lo != 1 else '')
        s += item.split(':')[1].replace('_', ' ')
        for eitem, (elo, ehi), ch in extras:
            e = eitem.split(':')[1].replace('_', ' ')
            n = f"{elo}-{ehi} " if elo != ehi else ''
            s += f"; {n}{e} " + ('always' if ch is None else f"{int(ch[0] * 100)}% (Fortune III {int(ch[3] * 100)}%)" if isinstance(ch, list) else f"{int(ch * 100)}%")
        drop_txt[oid] = s
    lines = ['# Ores of the realms', '',
             'Status: implemented 20/12/2026 on branch `wt/ores`; data and textures checked by `tools/ore_check.py` and the `OreTest` GameTest. '
             'Nothing here has been played yet: textures were judged on sheets, drops only by loot-table tests, rarity by a generation probe '
             '(see TESTING).', '',
             'Owner request: "variations of gold, diamond, iron and the like in Gehena and in the Limiar, I mean ores". Every vanilla ore family '
             'now has a Gehena variant (abyssal slate) and a Limiar variant (gloamstone), with its own drops and numbers. '
             'Texture rule (owner, 20/12/2026): "for the ores use the same texture of the ore, for example gold, just change the stone in the background", '
             'so every face is the vanilla ore vein, pixel for pixel, on the realm rock (see "Textures" below). '
             'Vanilla ores are no longer placed in either realm. Properties live in `RealmOres.java` (single source), data in `tools/realm_ores.py`, '
             'textures in `tools/tex_realm_ores2.py`, placement in `tools/gehena_world.py` and `tools/limiar_world.py`.', '',
             '## Coverage of the vanilla families', '',
             '| Vanilla ore | Gehena | Limiar |', '|---|---|---|',
             '| Coal | Abyssal Coal Ore | Gloam Coal Ore |', '| Copper | Abyssal Copper Ore | Gloam Copper Ore |',
             '| Iron | Abyssal Iron Ore | Spirit Iron Ore |', '| Gold | Abyssal Gold Ore | Frostgold Ore |',
             '| Redstone | Abyssal Redstone Ore | Moonlit Redstone Ore |', '| Lapis | Abyssal Lapis Ore | Silverroot Lapis Ore |',
             '| Diamond | Abyssal Diamond Ore | Silverroot Diamond Ore |', '| Emerald | Abyssal Emerald Ore | Cliff Emerald Ore |',
             '| Nether quartz | Umbral Quartz Ore (older) | Spirit Quartz Ore (older) |',
             '| Nether gold | covered by Abyssal Gold Ore (gold nuggets) | covered by Frostgold Ore (nugget bonus) |',
             '| Ancient debris | Gehenite Ore (older) | none: the Limiar has no tier above Exalted |',
             '| Pact minerals | in the Overworld and the Nether only | Gloam Bloodstone, Moonsteel and Sunstone Ore |', '',
             'There is no deepslate-style deeper variant: Gehena and the Limiar each have ONE rock under the surface layer (abyssal slate, gloamstone), '
             'so there are no depth layers to split. Gehena ores are the deep ones by design (abyssal slate is Gehena\'s deepslate).', '',
             '## Table', '',
             '| Ore | Realm | Hardness | Tool | Light | XP | Drops (per block, Fortune applies to the first item) | Glow layer |', '|---|---|---|---|---|---|---|---|']
    for o in ORES:
        lines.append(f"| {NAMES[o['id']][0]} (`{o['id']}`) | {o['realm']} | {o['hard']} / {o['blast']} | {TIER[o['id']]} | {o['light']}"
                     f"{' (lit 9)' if o['redstone'] else ''} | {o['xp'][0]}-{o['xp'][1]} | {drop_txt[o['id']]} | {'yes' if o['id'] in GLOWS else 'no'} |")
    lines += ['', 'Mining tool: `wood` means any pickaxe, otherwise the named tier or better (`needs_<tier>_tool` tags). All are in `mineable/pickaxe` '
              '(`requiresCorrectToolForDrops`). Silk Touch keeps the block. Every ore smelts and blasts (`recipe/smelting`).', '',
              '## Textures: the vanilla vein on the realm rock', '',
              'Every face is made by `python tools/tex_realm_ores2.py` (no drawing, deterministic): the vanilla ore face is read from the Minecraft client jar '
              '(the `deepslate_` family for Gehena, the stone family for the Limiar; the three pact minerals use the mod\'s own Overworld faces), the vein '
              'pixels are found (colour saturation above the rock for every ore but coal, whose dark lumps are found by luminance on the stone face and '
              'reused on the deepslate face), their exact vanilla colours are kept and the rock pixels around the vein that vanilla darkens are darkened '
              'by the same ratio. The background is the unrolled, untouched `abyssal_slate.png` (Gehena) or `gloamstone.png` (Limiar), so the ore tile '
              'is the rock beside it with a vein in it. The glow layer (13 ores) is the brightest 45 percent of the vein pixels; the lit redstone faces '
              '(`_on`) are the same vein one step brighter with a red tint on the rock around it and every vein pixel on the glow layer. One change of '
              'value: the coal of Gehena (deepslate coal is almost as dark as the slate): its lumps are darkened to half and the few light pixels '
              'lightened by a quarter, shape and hue vanilla. Sheet: `docs/gallery/ores-realms-0.3.png` (vanilla twin | ours | ours among eight tiles of '
              'its rock | 3 x 3 wall | glow pass).', '',
              '## Worldgen (written by the realm generators)', '',
              'Nominal blocks per chunk = veins x size x (1 - discard), before the vein is cut by air or caves. Heights are in blocks (the realms use '
              '`min_y` -64, height 384); `bottom+N` is relative to the world bottom.', '',
              '| Ore | Feature | Veins per chunk | Size | Discard on air | Height |', '|---|---|---|---|---|---|']
    for o in ORES:
        for (pf, cnt, size, disc, h) in feats.get(o['id'], []):
            lines.append(f"| `{o['id']}` | {pf} | {cnt} | {size} | {disc} | {h} |")
    lines += ['', 'Emerald is limited to mountain-like biomes (Gehena: Obsidian Spires, Glacier of Sorrow; Limiar: Glass Cliffs, Shrine Downs), like '
              'vanilla, and its veins are placed from the surface heightmap (2 to 10 blocks under it) because the cave biomes own everything under the surface layer: placed by height, as vanilla does, a probe found 3 blocks '
              'in 16 chunks of the highest spire and none under the highest cliff; every other ore is in every biome of its realm, including the cave biomes. No feature of this list is in an Overworld or Nether '
              'biome or modifier (`tools/ore_check.py` fails on a leak).', '']
    lines += HOSTS_AND_ECONOMY(), ["", PROBE.strip(), ""]
    lines = [x for part in lines for x in (part if isinstance(part, list) else [part])]
    (ROOT / 'docs/ORES.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')


def HOSTS_AND_ECONOMY():
    hosts = lambda t: ', '.join(f"`{v.split(':')[1]}`" for v in read(D / 'tags/block' / t)['values'])
    return ['', '## Host rock (which blocks an ore vein may replace)', '',
            f"- Gehena (`gehena_ore_replaceables`): {hosts('gehena_ore_replaceables.json')}. Every rock of every Gehena biome hosts ore, including `flesh_block`, the "
            "rock of the flesh maw (27 percent of the underground by volume): a first version left it out and a probe found 5 to 10 times less coal, iron and copper under the maw.",
            f"- Limiar (`limiar_ore_replaceables`): {hosts('limiar_ore_replaceables.json')}. `rooted_loam` is the whole mass of the Silverroot Hollows, so a province of them has ore. "
            "`gloam_loam` (the topsoil of every surface and the bulk of the Bone Warrens) is NOT a host, so no ore speckles a hillside; the Warrens keep only their cobbled-stone strata "
            "(about a fifth of the volume) as host: they are the poorest Limiar cave on purpose.",
            "- Single-rock hosts of the older gear-ladder ores (`gehena_slate_ore_replaceables`, `gehena_rime_ore_replaceables`, `gehena_salt_ore_replaceables`) are unchanged.", '',
            '## What the ores feed (economy and gear)', '',
            "The realm brain (`Economy.java`, `Realm`, `Parties`) never reads an ore item: it simulates five abstract goods per settlement and day (food, blood, steel, silver, relics). "
            "The goods turn into items in exactly two places, and the realm ores feed the same items: a robbed caravan (`Parties.robbed`) drops iron ingots for steel, silver ingots for "
            "silver and the faction's gem for relics; the truce trade (`Peace.good`) asks the Order for iron ingots. So no ore changes the supply of steel or silver in the simulation "
            "(`tools/brain_sim.py` is unchanged by this branch: see docs/BALANCE.md); what the ores change is the player's own route to the same items.", '',
            "| Realm ore | Item | Where the item goes (existing recipes, none added) |", '|---|---|---|',
            "| Abyssal Iron, Spirit Iron | raw iron, smelts to the vanilla iron ingot | the iron ingot every Noctis recipe, caravan and the Order's trade already use; vanilla tools and armour |",
            "| Gloam Coal (10%), Frostgold (18%) | silver nugget | 9 nuggets make a Silver Ingot (`silver_ingot_from_nuggets`): Silver Brand, silver shot, silver rings. Far less than the Overworld silver ore (72 raw silver per chunk), so the realms are a supplement, not a shortcut |",
            "| Spirit Iron (12%), Gloam Moonsteel | moonsteel nugget, raw moonsteel | 9 nuggets make Moonsteel (`moonsteel_from_nuggets`): werewolf Initiate and Adept gear, the same tier as the Overworld ore |",
            "| Abyssal Diamond (10%) | umbral quartz | the older Gehena quartz: masonry, clasps, the Exalted template duplication (counts as one of the seven Gehena gems) |",
            "| Silverroot Diamond (15%) | spirit quartz | each Bloodmaw Initiate piece needs one, spirit lamps need four: the dedicated Spirit Quartz Ore stays the main source |",
            "| Abyssal Coal (12%) | saltpetre | gunpowder (`gunpowder_from_saltpetre`), the same item as the Salt of Ashes ore |",
            "| Cliff Emerald (10%) | mirror silver | mirror glass (Limiar) |",
            "| Gloam Bloodstone, Moonsteel, Sunstone | the three pact minerals | the same items as the Overworld ores, so a pact's Initiate and Adept gear can be made from the Limiar alone |", '',
            "Choices made on review: Gehena copper pays 3 to 5 raw (it was 4 to 7) and Gloam copper 2 to 5 (it was 3 to 6), so the best case with Fortune III is the vanilla 20 raw per block (it was 28); "
            "the spirit quartz bonus on Limiar diamond is 15 percent of one (it was 25 percent of one or two), so diamonds no longer substitute for the quartz ore. Nothing was added to the "
            "forge, Foundry or smithing recipes: there is no 'realm ingot' item, and creating one would mean new tiers of gear, which docs/PROGRESSION.md does not have.", '']


# Measured by the OreTest GameTest on the real generators (8 x 8 chunks per region, every block read; 20/12/2026): ore blocks found, [lowest..highest y].
PROBE = """## Generation probe (OreTest, real chunk generation)

`OreTest` generates real chunks and reads every block. Default run: windows of 4 x 4 chunks, at most 15 s each, six windows (about 30 s in all): Gehena (chunk 40,40, flesh maw underground), Limiar (40,40), then the highest peak found in each realm (a search over a 64-block grid within 3000 blocks; no chunk is generated by the search) where emerald is asserted. `NOCTIS_ORE_RADIUS=4` makes the first two and the third region 8 x 8 chunks (64 chunks, about 20 s each). Nothing of the sort was seen outside its realm and no vanilla ore appeared in any window.

Ore blocks in 64 chunks (8 x 8), Gehena. "Before" is the first version of this table (flesh maw rock hosted no ore); "after" is with `flesh_block` in `gehena_ore_replaceables`:

| Ore | Gehena A (chunk 40,40, flesh maw) before | after | Gehena (-46,46) |
|---|---|---|---|
| Abyssal Coal | 1837 | 8845 | 6147 |
| Abyssal Copper | 847 | 3889 | 2938 |
| Abyssal Iron | 591 | 5290 | 4036 |
| Abyssal Gold | 433 | 2034 | 1832 |
| Abyssal Redstone | 1688 | 1999 | 1738 |
| Abyssal Lapis | 267 | 1669 | 1214 |
| Abyssal Diamond | 374 | 890 | 767 |

Gehena A also holds hemolite 4861, royal garnet 3613, gehenite 20 and saltpetre 7; window (-46,46) holds veil silver 3311.

Limiar, 64 chunks (40,40): Gloam Coal 9613 (before 9634), Gloam Copper 4022 (4035), Spirit Iron 5587 (5591), Frostgold 2668, Moonlit Redstone 2151, Silverroot Lapis 1561, Silverroot Diamond 975, Gloam Bloodstone 2821, Gloam Moonsteel 2758, Gloam Sunstone 2815, spirit quartz 2539, mirror silver 1585. The rock there is mostly moonlime, so the rooted loam and cobbled strata added to `limiar_ore_replaceables` change the counts by a handful only.

Default windows (16 chunks) as asserted by the test, final data:

| Window | Coal | Copper | Iron | Gold | Redstone | Lapis | Diamond | Emerald |
|---|---|---|---|---|---|---|---|---|
| Gehena (40,40) flesh maw | 2455 | 1051 | 1340 | 558 | 569 | 476 | 277 | 0 (not a mountain) |
| Gehena peak (Obsidian Spires, surface y 172) | 4583 | 1177 | 920 | 406 | 428 | 273 | 178 | 8 [y 137..167] |
| Limiar (40,40) | 2470 | 1132 | 1375 | 678 | 536 | 412 | 294 | 0 (not a mountain) |
| Limiar peak (Glass Cliffs, surface y 243) | 5238 | 1274 | 1339 | 650 | 598 | 386 | 257 | 15 [y 187..244] |

(Limiar iron is Spirit Iron, gold is Frostgold, redstone is Moonlit Redstone, lapis is Silverroot Lapis, diamond is Silverroot Diamond; the Limiar windows also hold bloodstone, moonsteel and sunstone 636 to 721 each, mirror silver 366 to 408 and spirit quartz 654 to 899.)

Reading the probe:

- Emerald was NOT generated by the first version (3 blocks in 16 chunks of the highest Gehena spire, none under the highest Limiar cliff): the cave biomes own everything under the surface layer, so a vein origin drawn from a height range almost never lands in a mountain biome column. The emerald features now start from the surface heightmap and move 2 to 10 blocks down, two veins a chunk in the four mountain biomes. Now seen: 8 and 15 blocks in 16 chunks of the highest peaks (about 0.5 to 1 a chunk). That is rare by design (vanilla emerald is rarer than diamond) but it is a count of two peak windows only; not seen in play.
- Gehena rock is not one stone: the flesh maw cave biome is `flesh_block` (27 percent of the underground by the census grid), which first hosted no ore and left coal, iron and copper 5 to 10 times scarcer there. `flesh_block` is now a host (a fleshy ore wall is the look of the realm), so the maw has about as many ores as the other caves.
- Limiar hosts everything on moonlime and gloamstone; counts follow the nominal vein sizes (coal 150 blocks per chunk, iron 87). The Bone Warrens keep a poor host (about one fifth cobbled strata) and `gloam_loam` is deliberately not a host (topsoil: it would speckle hillsides).
- Heights follow the feature JSON: deep ores stay under their feature ranges (diamond, redstone and lapis at or under y 13 to 22 origins, gold up to y 32); coal is at y -3 and above (a vein spreads a few blocks from its origin at y 0).
- The terrain tops out near y 70 outside mountains, so the upper part of the coal, copper and iron ranges (to 192 and 112) only matters under mountains, as in vanilla.
"""


def main():
    only_doc = '--doc' in sys.argv
    if not only_doc:
        for o in ORES:
            oid = o['id']
            put(A / 'blockstates' / f'{oid}.json', blockstate(oid))
            put(A / 'models/block' / f'{oid}.json', model(oid))
            if o['redstone']:
                put(A / 'models/block' / f'{oid}_on.json', model(oid, lit=True))
            put(A / 'items' / f'{oid}.json', {'model': {'type': 'minecraft:model', 'model': f'noctis:block/{oid}'}})
            put(D / 'loot_table/blocks' / f'{oid}.json', loot(oid))
        tags()
        smelting()
        lang()
    doc()
    print('realm_ores:', len(ORES), 'ores')


if __name__ == '__main__':
    main()
