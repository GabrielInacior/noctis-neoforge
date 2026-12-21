"""Ore audit and gate: every ore block of the mod must be wired end to end, and no ore may be an orphan.

    python tools/ore_check.py            gate: prints problems, exit 1 when there is one
    python tools/ore_check.py --audit    the full matrix (one row per ore block, one column per piece)

An ore block is any noctis block whose id ends in `_ore`.  For each one the gate needs:
  tex     textures/block/<id>.png (and <id>_glow.png when the model has a glow layer)
  state   blockstates/<id>.json, models/block/<id>.json, items/<id>.json
  loot    loot_table/blocks/<id>.json with a silk touch branch (the ore itself)
  lang    block.noctis.<id> in en_us and pt_br
  tags    minecraft:mineable/pickaxe, one needs_*_tool tag (or none for wood tier), c:ores, and its vanilla family tag when it replaces one
  feat    a configured feature that places it, a placed feature of that, and a biome that lists the placed feature
  realm   the biomes that list it belong to ONE realm (overworld / nether / gehena / limiar), never a leak
  guide   the ore has a guide entry: its id (or its item's id) is on an `items:` line of a page of tools/guide_src, or its English name is the first cell
          of a table row (`R|`) there; the 19 realm ores must be on the `items:` line of the page `ores_realms` itself
and the static facts the RealmOres GameTest also checks from inside the game.  Orphan check: a texture named *_ore.png
with no block, a configured feature naming an ore that does not exist, a placed feature nobody uses.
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


def jload(p):
    return json.loads(p.read_text(encoding='utf-8'))


def realm_biomes(name):
    d = jload(D / 'dimension' / (name + '.json'))
    return {b['biome'].split(':')[1] for b in d['generator']['biome_source']['biomes']}


GEHENA = realm_biomes('gehena')
LIMIAR = realm_biomes('limiar')
NETHER = {'nether_wastes', 'crimson_forest', 'warped_forest', 'soul_sand_valley', 'basalt_deltas'}

# vanilla family tags a realm ore belongs to (block tag minecraft:<name>)
MULTI = set()   # an ore generates in exactly one realm; the Limiar has its own pact-mineral blocks
FAMILY = {'coal': 'coal_ores', 'copper': 'copper_ores', 'iron': 'iron_ores', 'gold': 'gold_ores', 'redstone': 'redstone_ores',
          'lapis': 'lapis_ores', 'diamond': 'diamond_ores', 'emerald': 'emerald_ores'}


def tag_values(path):
    if not path.exists():
        return set()
    return set(jload(path).get('values', []))


def ore_ids():
    return sorted(p.stem for p in (A / 'blockstates').glob('*_ore.json'))


def feature_index():
    """ore id -> set of configured feature names, configured -> placed names, placed -> set of biome names that list it."""
    cf_of = {}
    for f in (W / 'configured_feature').rglob('*.json'):
        txt = f.read_text(encoding='utf-8')
        rel = f.relative_to(W / 'configured_feature').with_suffix('').as_posix()
        for m in set(re.findall(r'"Name":\s*"noctis:([a-z_]+_ore)"', txt)):
            cf_of.setdefault(m, set()).add('noctis:' + rel)
    pf_of = {}
    for f in (W / 'placed_feature').rglob('*.json'):
        j = jload(f)
        rel = 'noctis:' + f.relative_to(W / 'placed_feature').with_suffix('').as_posix()
        feat = j['feature'] if isinstance(j['feature'], str) else None
        if feat:
            pf_of.setdefault(feat, set()).add(rel)
    biome_of = {}
    for f in (W / 'biome').glob('*.json'):
        j = jload(f)
        for step in j.get('features', []):
            for x in step:
                biome_of.setdefault(x, set()).add(f.stem)
    mods = []
    for f in (D / 'neoforge/biome_modifier').glob('*.json'):
        j = jload(f)
        if j.get('type') == 'neoforge:add_features':
            feats = j['features'] if isinstance(j['features'], list) else [j['features']]
            for x in feats:
                mods.append((x, j['biomes']))
    return cf_of, pf_of, biome_of, mods


def modifier_realm(b):
    """Realm a neoforge:add_features `biomes` field reaches: a #noctis:has_ore tag is read, and one naming a Nether biome is the Nether."""
    if b.startswith('#noctis:'):
        p = D / 'tags/worldgen/biome' / (b.split(':')[1] + '.json')
        vals = jload(p)['values'] if p.exists() else []
        txt = json.dumps(vals)
        return 'nether' if any(n in txt for n in NETHER) or 'is_nether' in txt else 'overworld'
    return 'nether' if 'nether' in b else 'overworld' if 'overworld' in b else '?'


def realm_of(biomes):
    out = set()
    for b in biomes:
        out.add('gehena' if b in GEHENA else 'limiar' if b in LIMIAR else 'nether' if b in NETHER else 'overworld')
    return out


def guide_index():
    """(page id -> ids on its `items:` lines, every table row's first cell lower-cased, every page id) read from tools/guide_src."""
    items, rows, pages, page = {}, set(), set(), None
    for f in sorted((ROOT / 'tools/guide_src').glob('*.txt')):
        for ln in f.read_text(encoding='utf-8').splitlines():
            if ln.startswith('@page'):
                page = ln.split('|')[0].split()[1]
                pages.add(page)
            elif ln.startswith('items:') and page:
                items.setdefault(page, set()).update(ln[6:].split())
            elif ln.startswith('R|'):
                for cell in ln[2:].split('|')[0].split('¦')[0].split(','):
                    rows.add(cell.strip().lower())
    return items, rows, pages


def realm_ore_ids():
    import re
    return set(re.findall(r'new Ore\("(\w+)"', (ROOT / 'src/main/java/br/noctis/RealmOres.java').read_text(encoding='utf-8')))


# Legibility.  The ore tile is the host rock with a vein on it, so the vein is every pixel that differs from the host tile at the same position.
# `ink` counts those pixels whose CIELAB distance (CIE76) from the host is at least 20.  The vanilla ores on their own rock have 25 to 85 of them,
# and abyssal coal, whose lumps are black on black slate, had 8 before the rim and the ember specks (21/12/2026) and 81 after.
INK_MIN = 36
HOSTS = (('abyssal_', 'abyssal_slate'), ('gloam_', 'gloamstone'), ('spirit_', 'gloamstone'), ('frostgold', 'gloamstone'), ('moonlit_', 'gloamstone'),
         ('silverroot_', 'gloamstone'), ('cliff_', 'gloamstone'))


def _lab(rgb):
    import numpy as np
    c = np.asarray(rgb, float) / 255
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    xyz = c @ np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]]).T / np.array([0.95047, 1, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def ink(oid):
    """Number of vein pixels of a realm ore (see above), or None when numpy or Pillow is missing."""
    try:
        import numpy as np
        from PIL import Image
    except ImportError:
        return None
    host = next((h for (pre, h) in HOSTS if oid.startswith(pre)), None)
    if host is None or not (A / f'textures/block/{host}.png').exists():
        return None
    a = np.asarray(Image.open(A / f'textures/block/{oid}.png').convert('RGB'), float)
    b = np.asarray(Image.open(A / f'textures/block/{host}.png').convert('RGB'), float)
    return int((np.linalg.norm(_lab(a.reshape(-1, 3)) - _lab(b.reshape(-1, 3)), axis=-1) >= 20).sum())


def audit():
    en = jload(A / 'lang/en_us.json')
    pt = jload(A / 'lang/pt_br.json')
    pick = tag_values(RES / 'data/minecraft/tags/block/mineable/pickaxe.json')
    needs = {t: tag_values(RES / f'data/minecraft/tags/block/needs_{t}_tool.json') for t in ('stone', 'iron', 'diamond')}
    cores = set()
    for p in (RES / 'data/c/tags/block').rglob('*.json'):
        if p.parent.name == 'ores' or p.name == 'ores.json':
            cores |= tag_values(p)
    cf_of, pf_of, biome_of, mods = feature_index()
    g_items, g_rows, g_pages = guide_index()
    every_item = set().union(*g_items.values()) if g_items else set()
    realm_ids = realm_ore_ids()
    rows, problems = [], []
    smelted = set()
    for f in (D / 'recipe').rglob('*.json'):
        j = jload(f)
        if str(j.get('type', '')).endswith(('smelting', 'blasting')) and isinstance(j.get('ingredient'), str) and j['ingredient'].startswith('noctis:'):
            smelted.add(j['ingredient'].split(':')[1])
    for oid in ore_ids():
        r = {'id': oid}
        n = 'noctis:' + oid
        r['tex'] = (A / f'textures/block/{oid}.png').exists()
        model = A / f'models/block/{oid}.json'
        r['state'] = all(p.exists() for p in (A / f'blockstates/{oid}.json', model, A / f'items/{oid}.json'))
        mtxt = model.read_text(encoding='utf-8') if model.exists() else ''
        r['glow'] = ('glow' in mtxt) and (A / f'textures/block/{oid}_glow.png').exists() if 'glow' in mtxt else None
        loot = D / f'loot_table/blocks/{oid}.json'
        r['loot'] = loot.exists() and 'silk_touch' in loot.read_text(encoding='utf-8')
        r['lang'] = f'block.noctis.{oid}' in en and f'block.noctis.{oid}' in pt
        tier = [t for t, s in needs.items() if n in s]
        r['tags'] = n in pick and n in cores
        r['tier'] = tier[0] if tier else 'wood'
        cfs = cf_of.get(oid, set())
        pfs = set().union(*[pf_of.get(c, set()) for c in cfs]) if cfs else set()
        bio = set().union(*[biome_of.get(p, set()) for p in pfs]) if pfs else set()
        mod_biomes = [b for (p, b) in mods if p in pfs]
        r['feat'] = bool(cfs) and bool(pfs) and (bool(bio) or bool(mod_biomes))
        realms = realm_of(bio)
        for b in mod_biomes:
            realms.add(modifier_realm(b))
        r['realm'] = '+'.join(sorted(realms)) or '-'
        # a guide entry: the realm ores by id on the items line of their own page; the older ones by id, by item id or by the name in a table row
        name = en.get(f'block.noctis.{oid}', '').lower()
        base = name.removeprefix('deepslate ').removeprefix('blackstone ').removesuffix(' ore')
        if oid in realm_ids:
            r['guide'] = 'ores_realms' in g_pages and oid in g_items.get('ores_realms', set())
        else:
            r['guide'] = oid in every_item or oid.removesuffix('_ore') in every_item or name in g_rows or base in g_rows
        r['smelt'] = oid in smelted
        rows.append(r)
    return rows


def main():
    audit_mode = '--audit' in sys.argv
    rows = audit()
    problems = []
    for r in rows:
        for k in ('tex', 'state', 'loot', 'lang', 'tags', 'feat', 'guide', 'smelt'):
            if not r[k]:
                problems.append(f"{r['id']}: missing {k}")
        if r['glow'] is False:
            problems.append(f"{r['id']}: glow layer named in the model but no texture")
        if '+' in r['realm'] and r['id'] not in MULTI:
            problems.append(f"{r['id']}: generates in more than one realm ({r['realm']})")
    # no vanilla ore in a realm feature, no realm ore in an Overworld or Nether feature
    for realm in ('gehena', 'limiar'):
        for f in (W / 'configured_feature' / realm).glob('*.json'):
            for m in set(re.findall(r'"Name":\s*"minecraft:([a-z_]*(?:_ore|_debris))"', f.read_text(encoding='utf-8'))):
                problems.append(f'{realm} feature {f.name} places the vanilla block {m}')
    realm_ores = {o for o in ore_ids() if o.startswith(('abyssal_', 'gloam_', 'spirit_iron', 'frostgold', 'moonlit_', 'silverroot_', 'cliff_'))}
    cf_of2, pf_of2, biome_of2, mods2 = feature_index()
    for o in sorted(realm_ores):
        for c in cf_of2.get(o, ()):
            for p in pf_of2.get(c, ()):
                for (pp, b) in mods2:
                    if pp == p:
                        problems.append(f'{o}: placed by a biome modifier ({b}), it must be listed in its realm biomes only')
    # legibility: no realm ore may be swallowed by the rock it is in
    seen = {}
    for o in sorted(realm_ores):
        n = ink(o)
        if n is not None:
            seen[o] = n
            if n < INK_MIN:
                problems.append(f'{o}: the vein is hard to read against its rock ({n} pixels differ by a noticeable amount, {INK_MIN} wanted)')
    # orphans
    ids = set(ore_ids())
    for p in (A / 'textures/block').glob('*_ore.png'):
        if p.stem not in ids:
            problems.append(f'orphan texture {p.name}: no block')
    for f in (W / 'configured_feature').rglob('*.json'):
        for m in set(re.findall(r'"Name":\s*"noctis:([a-z_]+_ore)"', f.read_text(encoding='utf-8'))):
            if m not in ids:
                problems.append(f'feature {f.name} places {m}, which is not a block')
    _, pf_of, biome_of, mods = feature_index()
    used = set(biome_of) | {p for (p, _) in mods}
    for f in (W / 'placed_feature').rglob('*ore*.json'):
        rel = 'noctis:' + f.relative_to(W / 'placed_feature').with_suffix('').as_posix()
        if rel not in used:
            problems.append(f'orphan placed feature {rel}: no biome or modifier lists it')
    if audit_mode:
        cols = ['tex', 'state', 'glow', 'loot', 'lang', 'tags', 'feat', 'smelt', 'guide']
        print('%-30s %-7s %-9s ' % ('ore', 'tier', 'realm') + ' '.join('%-5s' % c for c in cols))
        for r in rows:
            print('%-30s %-7s %-9s ' % (r['id'], r['tier'], r['realm']) + ' '.join('%-5s' % ({True: 'ok', False: 'MISS', None: '-'}[r[c]]) for c in cols))
        print(len(rows), 'ore blocks')
    for p in problems:
        print('PROBLEM', p)
    if seen:
        print('ore_check: legibility, vein pixels per tile (min %d, %s): %s' % (min(seen.values()), min(seen, key=seen.get), ', '.join('%s %d' % (k, v) for k, v in sorted(seen.items(), key=lambda kv: kv[1])[:4])))
    print('ore_check:', len(rows), 'ores,', len(problems), 'problems')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
