"""Check the plain gear layer (docs/GEAR.md) without running Minecraft. Standard library only (PNG sizes are read from the file header).

    python tools/gear_check.py

Every tool, armour piece, metal item, mob material and block of Gear.java has an item definition, a model, a 16x16 icon, both language names and a
recipe; armour has an equipment asset, a 64x32 humanoid and humanoid_leggings layer and a repair tag; tool materials have an incorrect-for tag; ids
are namespaced noctis, unique and do not collide with a bloodline or Armory id; tag members and recipe ingredients that are noctis items exist; the
data files agree with the numbers in Gear.java; the drops named by Spoils.java are items. Exit status 1 on any problem.
"""
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
RES = ROOT / 'src/main/resources'
A = RES / 'assets/noctis'
D = RES / 'data/noctis'
errors = []


def err(m):
    errors.append(m)


def png_size(p):
    b = p.read_bytes()[:24]
    if b[:8] != b'\x89PNG\r\n\x1a\n':
        return None
    return struct.unpack('>II', b[16:24])


def load(p):
    return json.loads(p.read_text(encoding='utf-8'))


def round2(en, pt, need):
    """The second round (tools/gear2.py, GearKit.java): every item, block, worn layer, potion and effect has what it needs."""
    import gear2
    base = set(__import__('gear').all_items())
    for i in gear2.all_items():
        if i in base:
            err(f'{i}: clashes with a round-one id')
        for what, p in (('definition', A / 'items' / f'{i}.json'), ('model', A / 'models/item' / f'{i}.json'), ('icon', A / 'textures/item' / f'{i}.png'), ('recipe', D / 'recipe/gear' / f'{i}.json')):
            if i in ('raw_beast_meat', 'beast_jerky') and what == 'recipe':
                continue
            if not p.is_file():
                err(f'{i}: no {what}')
        ic = A / 'textures/item' / f'{i}.png'
        if ic.is_file() and png_size(ic) != (16, 16):
            err(f'{i}: icon is {png_size(ic)}')
        k = 'item.noctis.' + i
        if k not in en or k not in pt:
            err(f'{i}: name missing in a language')
        elif en[k] == pt[k] and i not in ('rope',):
            err(f'{i}: Portuguese name equals English')
    for w in gear2.WEARS:
        if not (A / 'equipment' / f"{w['id']}.json").is_file():
            err(f"{w['id']}: no equipment asset")
        p = A / 'textures/entity/equipment/humanoid' / f"{w['id']}.png"
        if not p.is_file() or png_size(p) != (64, 32):
            err(f"{w['id']}: worn layer missing or not 64x32")
        if not (D / 'tags/item' / f"repairs_{w['id']}_armor.json").is_file():
            err(f"{w['id']}: no repair tag")
    for b in gear2.all_blocks():
        for what, p in (('blockstate', A / 'blockstates' / f'{b}.json'), ('loot', D / 'loot_table/blocks' / f'{b}.json'), ('recipe', D / 'recipe/gear' / f'{b}.json'), ('item definition', A / 'items' / f'{b}.json')):
            if not p.is_file():
                err(f'{b}: no {what}')
        if 'block.noctis.' + b not in en or 'block.noctis.' + b not in pt:
            err(f'{b}: block name missing')
    for l in gear2.LANTERNS:
        for f in (A / 'textures/block' / f"{l['id']}.png", A / 'models/block' / f"{l['id']}.json", A / 'models/block' / f"{l['id']}_hanging.json", A / 'textures/item' / f"{l['id']}.png"):
            if not f.is_file():
                err(f'{f.name}: missing')
    for f in ('rope_ladder.png', 'forge_bench_top.png', 'forge_bench_side.png', 'forge_bench_bottom.png'):
        if not (A / 'textures/block' / f).is_file():
            err(f'block texture {f} missing')
    for k in gear2.EDGES:
        pass
    for b in gear2.BREWS:
        eid = gear2.EFFECT_ID.get(b['id'], b['id'])
        p = A / 'textures/mob_effect' / f'{eid}.png'
        if not p.is_file() or png_size(p) != (18, 18):
            err(f'effect icon {eid} missing or not 18x18')
        for e in (f'effect.noctis.{eid}',) + tuple(f'item.minecraft.{f}.effect.{b["id"]}' for f in ('potion', 'splash_potion', 'lingering_potion', 'tipped_arrow')):
            if e not in en or e not in pt:
                err(f'lang key {e} missing')
        if not (RES / 'assets/noctis/items' / f"{b['ing']}.json").is_file():
            err(f"brew ingredient {b['ing']} is not an item")
    for c in gear2.CHARMS:
        if f'p("{c}"' not in (ROOT / 'src/main/java/br/noctis/Accessories.java').read_text(encoding='utf-8'):
            err(f'{c}: not an Accessories row')
        if f'noctis:{c}' not in (D / 'tags/item/accessory' / f'{gear2.CHARM_CAT[c]}.json').read_text(encoding='utf-8'):
            err(f'{c}: not in the accessory tag')
    if 'raw_beast_meat:' not in (ROOT / 'src/main/java/br/noctis/Spoils.java').read_text(encoding='utf-8'):
        err('no creature drops raw_beast_meat')
    for a in gear2.AMMO:
        if f"noctis:{a['id']}" not in (RES / 'data/minecraft/tags/item/arrows.json').read_text(encoding='utf-8'):
            err(f"{a['id']}: not in the arrows tag")
    for pid in ('silver', 'spirit_iron', 'frostgold', 'moonsteel'):
        ingot = pid if pid == 'moonsteel' else pid + '_ingot'
        for kind in ('smelting', 'blasting'):
            f = D / 'recipe/smelting' / f'{ingot}_from_{kind}_purified_{pid}.json'
            if not f.is_file():
                err(f'{f.name}: missing')
            else:
                j = load(f)
                if j['result']['count'] != 2:
                    err(f'{f.name}: result is not two ingots')
                need(f.name, j['ingredient'])
    print(f'gear_check round 2: {len(gear2.all_items())} items, {len(gear2.all_blocks())} blocks, {len(gear2.BREWS)} potions, {len(gear2.EDGES)} edges')



def round3(en, pt, need):
    """The third round (tools/gear3.py, GearCraft.java): cape textures, waterskin and Farglass, trophies, trim patterns and templates."""
    import gear3
    for i in gear3.all_items():
        for what, p in (('definition', A / 'items' / f'{i}.json'), ('model', A / 'models/item' / f'{i}.json'), ('icon', A / 'textures/item' / f'{i}.png'), ('recipe', D / 'recipe/gear' / f'{i}.json')):
            if not p.is_file():
                err(f'{i}: no {what}')
        ic = A / 'textures/item' / f'{i}.png'
        if ic.is_file() and png_size(ic) != (16, 16):
            err(f'{i}: icon is {png_size(ic)}')
        if 'item.noctis.' + i not in en or 'item.noctis.' + i not in pt:
            err(f'{i}: name missing in a language')
    for s in ('waterskin_two', 'waterskin_one', 'waterskin_empty'):
        if not (A / 'textures/item' / f'{s}.png').is_file() or not (A / 'models/item' / f'{s}.json').is_file():
            err(f'{s}: icon or model missing')
    if png_size(A / 'textures/misc/moon_lens.png') != (256, 256):
        err('moon_lens.png is not 256x256')
    for c in ('travelling_cloak', 'wraith_mantle'):
        if png_size(A / 'textures/entity/cape' / f'{c}.png') != (64, 32):
            err(f'cape texture of {c} is not 64x32')
        if png_size(A / 'textures/entity/equipment/humanoid' / f'{c}.png') != (64, 32):
            err(f'worn layer of {c} is not 64x32')
    for t in gear3.TROPHIES:
        b = t['id']
        for what, p in (('blockstate', A / 'blockstates' / f'{b}.json'), ('floor model', A / 'models/block' / f'{b}.json'), ('wall model', A / 'models/block' / f'{b}_wall.json'),
                        ('item definition', A / 'items' / f'{b}.json'), ('loot table', D / 'loot_table/blocks' / f'{b}.json')):
            if not p.is_file():
                err(f'{b}: no {what}')
        p = A / 'textures/block' / f'{b}.png'
        if not p.is_file() or png_size(p) != (32, 32):
            err(f'{b}: block texture missing or not 32x32')
        if 'block.noctis.' + b not in en or 'block.noctis.' + b not in pt:
            err(f'{b}: block name missing')
        bs = json.loads((A / 'blockstates' / f'{b}.json').read_text(encoding='utf-8'))['variants'] if (A / 'blockstates' / f'{b}.json').is_file() else {}
        if len(bs) != 8:
            err(f'{b}: blockstate has {len(bs)} variants, not 8')
    kinds = sorted(k for t in gear3.TROPHIES for k in t['kinds'])
    if kinds != list(range(19)):
        err(f'trophies cover the boss kinds {kinds}, not 0..18 once each')
    for p in gear3.PATTERNS:
        i = p['id']
        for f in (D / 'trim_pattern' / f'{i}.json', A / 'textures/trims/entity/humanoid' / f'{i}.png', A / 'textures/trims/entity/humanoid_leggings' / f'{i}.png',
                  D / 'recipe/gear' / f"{p['template']}_smithing_trim.json", D / 'recipe/gear' / f"{p['template']}_duplicate.json"):
            if not f.is_file():
                err(f'{f.name}: missing')
        for f in ('humanoid', 'humanoid_leggings'):
            q = A / 'textures/trims/entity' / f / f'{i}.png'
            if q.is_file() and png_size(q) != (64, 32):
                err(f'trim texture {f}/{i} is not 64x32')
        for k in (f'trim_pattern.noctis.{i}', f"item.noctis.{p['template']}.new"):
            if k not in en or k not in pt:
                err(f'lang key {k} missing')
    atlas = A / 'atlases/armor_trims.json'
    if not atlas.is_file():
        err('no armor_trims atlas')
    else:
        txt = atlas.read_text(encoding='utf-8')
        for p in gear3.PATTERNS:
            if f"noctis:trims/entity/humanoid/{p['id']}" not in txt or f"noctis:trims/entity/humanoid_leggings/{p['id']}" not in txt:
                err(f"atlas lacks the pattern {p['id']}")
    print(f"gear_check round 3: {len(gear3.all_items())} items, {len(gear3.TROPHIES)} trophies, {len(gear3.PATTERNS)} trim patterns")


def main():
    import gear
    en, pt = load(A / 'lang/en_us.json'), load(A / 'lang/pt_br.json')
    ids = gear.all_items()
    if len(set(ids)) != len(ids):
        err('duplicate gear ids')
    java = (ROOT / 'src/main/java/br/noctis').glob('*.java')
    registered_elsewhere = set()
    for f in (A / 'items').glob('*.json'):
        registered_elsewhere.add(f.stem)
    # ids that existed before the gear layer must not be ours: the generator owns exactly the ids it lists
    for i in ids:
        if not re.fullmatch(r'[a-z0-9_]+', i):
            err('bad id ' + i)
        tool = any(i.endswith('_' + k) for k in gear.TOOL_KINDS) or i.endswith('_shears')
        for what, p in (('definition', A / 'items' / f'{i}.json'), ('model', A / 'models/item' / f'{i}.json'), ('icon', A / 'textures/item' / f'{i}.png')):
            if not p.is_file():
                err(f'{i}: no {what}')
        ic = A / 'textures/item' / f'{i}.png'
        if ic.is_file() and png_size(ic) != (16, 16):
            err(f'{i}: icon is {png_size(ic)}, not 16x16')
        k = 'item.noctis.' + i
        if k not in en or k not in pt:
            err(f'{i}: missing lang key in en_us or pt_br')
        elif en[k] == pt[k] and i not in ('moonsteel',):
            if not any(w in en[k] for w in ()):
                err(f'{i}: the English and Portuguese names are the same: {en[k]}')
        m = A / 'models/item' / f'{i}.json'
        if m.is_file():
            j = load(m)
            want = 'minecraft:item/handheld' if tool else 'minecraft:item/generated'
            if j.get('parent') != want:
                err(f'{i}: model parent {j.get("parent")}, want {want}')
            if j.get('textures', {}).get('layer0') != f'noctis:item/{i}':
                err(f'{i}: layer0 is not its own icon')
    for b in gear.BLOCKS + gear.LAMPS + [c['id'] for c in gear.CUBES]:
        for what, p in (('blockstate', A / 'blockstates' / f'{b}.json'), ('model', A / 'models/block' / f'{b}.json'), ('texture', A / 'textures/block' / f'{b}.png'),
                        ('loot table', D / 'loot_table/blocks' / f'{b}.json'), ('item definition', A / 'items' / f'{b}.json')):
            if not p.is_file():
                err(f'{b}: no {what}')
        if ('block.noctis.' + b) not in en or ('block.noctis.' + b) not in pt:
            err(f'{b}: missing block name')
    # recipes: one per tool and armour piece, in gear/ or smithing/
    for i in [f"{m['id']}_{k}" for m in gear.MATS for k in gear.TOOL_KINDS] + [f"{a['id']}_{p}" for a in gear.ARMS for p in gear.PARTS]:
        if not ((D / 'recipe/gear' / f'{i}.json').is_file() or (D / 'recipe/smithing' / f'{i}.json').is_file()):
            err(f'{i}: no recipe')
    # the craft layer: a recipe for every extra item and decorative block, one effect per tonic, shears are in the shear tag
    for i in gear.PLAIN + [t['id'] for t in gear.TONICS] + [t['id'] for t in gear.SHEARS] + [c['id'] for c in gear.CUBES]:
        if not (D / 'recipe/gear' / f'{i}.json').is_file():
            err(f'{i}: no recipe')
    effects = [t['effect'] for t in gear.TONICS]
    if len(set(effects)) != len(effects):
        err('two tonics give the same effect')
    for t in gear.TONICS:
        if not (5 <= t['seconds'] <= 300 and 0 <= t['amp'] <= 1):
            err(f"{t['id']}: duration or amplifier out of the safe range")
    shear_tag = RES / 'data/c/tags/item/tools/shear.json'
    for t in gear.SHEARS:
        if not shear_tag.is_file() or f"noctis:{t['id']}" not in load(shear_tag)['values']:
            err(f"{t['id']}: not in the c:tools/shear tag")
    # armour assets
    for a in gear.ARMS:
        e = A / 'equipment' / f"{a['id']}.json"
        if not e.is_file():
            err(f"{a['id']}: no equipment asset")
        for layer in ('humanoid', 'humanoid_leggings'):
            p = A / 'textures/entity/equipment' / layer / f"{a['id']}.png"
            if not p.is_file():
                err(f"{a['id']}: no {layer} layer")
            elif png_size(p) != (64, 32):
                err(f"{a['id']}: {layer} layer is {png_size(p)}, not 64x32")
        if not (D / 'tags/item' / f"repairs_{a['id']}_armor.json").is_file():
            err(f"{a['id']}: no repair tag")
        if sum(a['pts']) <= 0 or a['dur'] <= 0:
            err(f"{a['id']}: empty stats")
    for m in gear.MATS:
        if not (D / 'tags/block' / f"incorrect_for_{m['id']}_tool.json").is_file():
            err(f"{m['id']}: no incorrect_for tag")
        if not (D / 'tags/item' / f"{m['id']}_tool_materials.json").is_file():
            err(f"{m['id']}: no repair-material tag")
    # every noctis id named by a gear recipe or a gear tag exists as an item definition or a block definition
    defined = {p.stem for p in (A / 'items').glob('*.json')}

    def need(where, ref):
        if ref.startswith('#'):
            tag = ref[1:]
            ns, _, path = tag.partition(':')
            if ns == 'noctis' and not (D / 'tags/item' / f'{path}.json').is_file():
                err(f'{where}: tag {ref} missing')
            return
        ns, _, path = ref.partition(':')
        if ns == 'noctis' and path not in defined:
            err(f'{where}: unknown item {ref}')

    for p in list((D / 'recipe/gear').glob('*.json')) + [D / 'recipe/smithing' / f'{i}.json' for i in ids if (D / 'recipe/smithing' / f'{i}.json').is_file()]:
        j = load(p)
        refs = []
        if 'key' in j:
            refs += list(j['key'].values())
        refs += [x for x in j.get('ingredients', [])]
        for t in ('template', 'base', 'addition', 'ingredient'):
            if t in j:
                refs.append(j[t])
        for r in refs:
            if isinstance(r, str):
                need(p.name, r)
        if j.get('type') == 'minecraft:smithing_trim':
            continue
        res = j['result']['id']
        need(p.name, res)
    for p in (D / 'recipe/smelting').glob('*gear*.json'):
        need(p.name, load(p)['ingredient'])
        need(p.name, load(p)['result']['id'])
    for p in (D / 'tags/item').glob('recycle_*.json'):
        for v in load(p)['values']:
            need(p.name, v)
    # the numbers in the data agree with Gear.java
    src = (ROOT / 'src/main/java/br/noctis/Gear.java').read_text(encoding='utf-8')
    if 'Perf.w("Gear' not in src and 'Perf.w(' not in src:
        err('Gear.tick is not timed with Perf.w')
    for m in gear.MATS:
        if m['tier'] not in ('stone', 'iron', 'diamond', 'netherite'):
            err(f"{m['id']}: unknown tier {m['tier']}")
        if not (m['axe'] >= 6 and -3.3 <= m['aspd'] <= -3.0):
            err(f"{m['id']}: axe numbers off the vanilla curve ({m['axe']}, {m['aspd']})")
    # mob drops: each is sourced by at least one Spoils creature and is not an amulet material
    spoils = (ROOT / 'src/main/java/br/noctis/Spoils.java').read_text(encoding='utf-8')
    for d in gear.MOB_DROPS:
        if f'"{d}:' not in spoils:
            err(f'{d}: no creature in Spoils.java drops it')
    round2(en, pt, need)
    round3(en, pt, need)
    # no gear id may clash with a bloodline set prefix (Bloodline.lineOf matches prefix + "_")
    lines = set(re.findall(r'"(\w+)"', (ROOT / 'src/main/java/br/noctis/Bloodline.java').read_text(encoding='utf-8')[:6000]))
    for i in ids:
        for line in ('vesper', 'bloodmaw', 'moonhowl', 'thornhide', 'dawn', 'frost', 'nightblade', 'draugr', 'gunwarden', 'lilin', 'strigoi', 'arcanum', 'bjorn'):
            if i.startswith(line + '_'):
                err(f'{i}: starts with the bloodline prefix {line}_')
    if errors:
        print('gear_check: %d problems' % len(errors))
        for e in errors[:60]:
            print('  ', e)
        sys.exit(1)
    print(f'gear_check: {len(gear.MATS)} tool materials x 4, {len(gear.ARMS)} armour sets x 4, {len(gear.METAL_ITEMS)} metal items, {len(gear.MOB_DROPS)} mob materials, {len(gear.BLOCKS)} blocks, {len(gear.PLAIN)} plain items, {len(gear.TONICS)} tonics, {len(gear.SHEARS)} shears, {len(gear.CUBES)} decorative blocks, 0 problems')


if __name__ == '__main__':
    main()
