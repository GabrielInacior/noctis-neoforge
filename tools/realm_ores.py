"""Data of the realm ores (docs/ORES.md): loot, models, tags, smelting, language and the documentation table.

    python tools/realm_ores.py            write everything (idempotent); also fills the smelting gaps of the older realm gem ores
    python tools/realm_ores.py --doc      only rewrite docs/ORES.md

Source of truth: the `new Ore(...)` table of src/main/java/br/noctis/RealmOres.java (hardness, resistance, experience, light, sound) for
properties, and DROPS / TIER below for what an ore gives and which tool opens it.  Worldgen is written by tools/gehena_world.py and
tools/limiar_world.py (their ore features); this tool only reads the written features to put the numbers in the documentation.
Textures: tools/tex_realm_ores.py.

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
    'abyssal_copper_ore': ('minecraft:raw_copper', (4, 7), ORE_DROPS, []),
    'abyssal_iron_ore': ('minecraft:raw_iron', (1, 2), ORE_DROPS, []),
    'abyssal_gold_ore': ('minecraft:raw_gold', (1, 1), ORE_DROPS, [('minecraft:gold_nugget', (2, 5), None)]),
    'abyssal_redstone_ore': ('minecraft:redstone', (5, 7), UNIFORM, []),
    'abyssal_lapis_ore': ('minecraft:lapis_lazuli', (6, 11), UNIFORM, []),
    'abyssal_diamond_ore': ('minecraft:diamond', (1, 1), ORE_DROPS, [('noctis:umbral_quartz', (1, 1), FORT(.10, .04))]),
    'abyssal_emerald_ore': ('minecraft:emerald', (1, 2), ORE_DROPS, []),
    # Limiar: the vanilla yield plus a twist of the realm.
    'gloam_coal_ore': ('minecraft:coal', (1, 1), ORE_DROPS, [('noctis:silver_nugget', (1, 1), FORT(.10, .03))]),
    'gloam_copper_ore': ('minecraft:raw_copper', (3, 6), ORE_DROPS, []),
    'spirit_iron_ore': ('minecraft:raw_iron', (1, 1), ORE_DROPS, [('noctis:moonsteel_nugget', (1, 1), FORT(.12, .03))]),
    'frostgold_ore': ('minecraft:raw_gold', (1, 1), ORE_DROPS, [('minecraft:gold_nugget', (1, 2), None), ('noctis:silver_nugget', (1, 1), FORT(.18, .04))]),
    'moonlit_redstone_ore': ('minecraft:redstone', (4, 6), UNIFORM, [('minecraft:glowstone_dust', (1, 1), FORT(.10, .04))]),
    'silverroot_lapis_ore': ('minecraft:lapis_lazuli', (5, 9), UNIFORM, [('minecraft:amethyst_shard', (1, 1), FORT(.12, .04))]),
    'silverroot_diamond_ore': ('minecraft:diamond', (1, 1), ORE_DROPS, [('noctis:spirit_quartz', (1, 2), FORT(.25, .07))]),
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
def model(oid):
    if oid not in GLOWS:
        return {'parent': 'minecraft:block/cube_all', 'textures': {'all': f'noctis:block/{oid}'}}
    faces = ('down', 'up', 'north', 'south', 'west', 'east')
    t = {'particle': f'noctis:block/{oid}'}
    for f in faces:
        t['f_' + f] = f'noctis:block/{oid}'
        t['g_' + f] = f'noctis:block/{oid}_glow'
    cube = lambda k, **extra: dict({'from': [0, 0, 0], 'to': [16, 16, 16]}, **extra,
                                   faces={f: {'texture': f'#{k}_{f}', 'cullface': f} for f in faces})
    return {'parent': 'minecraft:block/block', 'textures': t,
            'elements': [cube('f'), cube('g', shade=False, light_emission=15)], 'render_type': 'minecraft:cutout'}


def blockstate(oid):
    m = {'model': f'noctis:block/{oid}'}
    if BY[oid]['redstone']:
        return {'variants': {'lit=false': m, 'lit=true': m}}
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
    pairs = {o['id']: SMELT[o['family']] for o in ORES}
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
             'now has a Gehena variant (abyssal slate) and a Limiar variant (gloamstone), with its own silhouette, host dressing, drops and numbers. '
             'Vanilla ores are no longer placed in either realm. Properties live in `RealmOres.java` (single source), data in `tools/realm_ores.py`, '
             'textures in `tools/tex_realm_ores.py`, placement in `tools/gehena_world.py` and `tools/limiar_world.py`.', '',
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
              '## Worldgen (written by the realm generators)', '',
              'Nominal blocks per chunk = veins x size x (1 - discard), before the vein is cut by air or caves. Heights are in blocks (the realms use '
              '`min_y` -64, height 384); `bottom+N` is relative to the world bottom.', '',
              '| Ore | Feature | Veins per chunk | Size | Discard on air | Height |', '|---|---|---|---|---|---|']
    for o in ORES:
        for (pf, cnt, size, disc, h) in feats.get(o['id'], []):
            lines.append(f"| `{o['id']}` | {pf} | {cnt} | {size} | {disc} | {h} |")
    lines += ['', 'Emerald is limited to mountain-like biomes (Gehena: Obsidian Spires, Glacier of Sorrow; Limiar: Glass Cliffs, Shrine Downs), like '
              'vanilla; every other ore is in every biome of its realm, including the cave biomes. No feature of this list is in an Overworld or Nether '
              'biome or modifier (`tools/ore_check.py` fails on a leak).', '']
    lines += ["", PROBE.strip(), ""]
    (ROOT / 'docs/ORES.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')


# Measured by the OreTest GameTest on the real generators (8 x 8 chunks per region, every block read; 20/12/2026): ore blocks found, [lowest..highest y].
PROBE = """## Generation probe (OreTest, real chunk generation)

Ore blocks found in 64 chunks (8 x 8) of real generation, per region; nothing of the sort was seen outside its realm and no vanilla ore appeared in any region of either realm.

| Ore | Gehena A (chunk 40,40, flesh maw underground) | Gehena B (-90,130, mountains) | Gehena C (150,-70) |
|---|---|---|---|
| Abyssal Coal | 1837 [0..76] | 15369 [-3..155] | 1973 [26..60] |
| Abyssal Copper | 847 [-7..76] | 4433 [-16..108] | 1115 [34..60] |
| Abyssal Iron | 591 [-63..71] | 3914 [-63..70] | 733 [-63..58] |
| Abyssal Gold | 433 [-63..18] | 992 [-63..22] | 325 [-63..-37] |
| Abyssal Redstone | 1688 [-63..-38] | 1392 [-63..-34] | 1305 [-63..-38] |
| Abyssal Lapis | 267 [-63..62] | 1133 [-63..63] | 224 [-63..58] |
| Abyssal Diamond | 374 [-63..-24] | 456 [-63..10] | 310 [-63..-38] |
| Abyssal Emerald | 0 | 0 | 0 |

| Ore | Limiar (chunk 40,40) |
|---|---|
| Gloam Coal | 9634 [-3..71] |
| Gloam Copper | 4035 [-18..75] |
| Spirit Iron | 5591 [-63..71] |
| Frostgold | 2668 [-62..25] |
| Moonlit Redstone | 2151 [-63..-33] |
| Silverroot Lapis | 1564 [-63..61] |
| Silverroot Diamond | 973 [-63..13] |
| Gloam Bloodstone, Moonsteel, Sunstone | 2826, 2762, 2815 [-57..48] |
| Cliff Emerald | 0 |

Reading the probe:

- Emerald was not found in any probed region: it only forms under four biomes (see above), none of which was in these 64-chunk windows. Its placement is proven by data (the feature is in those biome files and `ore_check.py` passes) but NOT yet seen generated. Treat as unverified.
- Gehena depends heavily on the rock under your feet. Region A sits over the flesh maw cave biome: its rock is `flesh_block`, which hosts no ore by design (`gehena_world.py` removes it from `STONES`), so coal, iron and copper are 5 to 10 times scarcer there (about 29 coal blocks per chunk against 240 in the mountains of region B, and 9 iron against 61). About a quarter of the Gehena underground is flesh maw. A player digging in it finds redstone, diamond and the other deep ores only in the basalt below -24. This is the main thing to watch in a first play: if it feels barren, add `flesh_block` to the ore host tag or give the flesh maw its own vein feature.
- The Limiar rock (moonlime, gloamstone) hosts everything, and counts follow the nominal vein sizes: coal 150 blocks per chunk, iron 87.
- Heights follow the feature JSON: deep ores (diamond, redstone, lapis, gold) stay at or under y 22; coal is at y -3 and above (a vein spreads a few blocks from its origin at y 0).
- The terrain tops out near y 70 outside mountains, so the upper part of the coal, copper and iron ranges (to 192 and 112) only matters under mountains, as in vanilla.
"""


def main():
    only_doc = '--doc' in sys.argv
    if not only_doc:
        for o in ORES:
            oid = o['id']
            put(A / 'blockstates' / f'{oid}.json', blockstate(oid))
            put(A / 'models/block' / f'{oid}.json', model(oid))
            put(A / 'items' / f'{oid}.json', {'model': {'type': 'minecraft:model', 'model': f'noctis:block/{oid}'}})
            put(D / 'loot_table/blocks' / f'{oid}.json', loot(oid))
        tags()
        smelting()
        lang()
    doc()
    print('realm_ores:', len(ORES), 'ores')


if __name__ == '__main__':
    main()
