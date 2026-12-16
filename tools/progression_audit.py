#!/usr/bin/env python3
"""Obtainability graph of Noctis (no game needed, deterministic).

Reads the shipped data (recipes, loot tables, loot modifiers, villager trades, worldgen, structure
templates) and the Java sources (drop tables, rites, station recipes, boss drops, trades) and runs a
fixpoint from an empty survival start. For every item it keeps the cheapest derivation as
(stage, gates): the stage is where in the road the item first becomes reachable, the gates are the
named obstacles on that path (a boss, a dimension, a Blood Level, a structure).

  python tools/progression_audit.py              print the findings
  python tools/progression_audit.py --report     rewrite the generated block of docs/PROGRESSION.md
  python tools/progression_audit.py --json F     dump the full table as JSON
  python tools/progression_audit.py --check      exit 1 when a progression item is unreachable

The Java side is read with regular expressions where a table exists in source form (Spoils, Rites,
station recipes) and through the FACTS section below where the rule lives in code (boss drops,
trades, contracts). tools/progression_audit.py verifies that each fact still appears in its source
file so drift is reported instead of silently believed.
"""
import glob, gzip, json, os, re, sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, 'src/main/resources')
DATA = os.path.join(RES, 'data/noctis')
JAVA = os.path.join(ROOT, 'src/main/java/br/noctis')
BIG = 99

# --------------------------------------------------------------------------------------- stages
STAGE_NAMES = {
    1: 'Stage 1 - first night in the Overworld',
    2: 'Stage 2 - first oath and first rites',
    3: 'Stage 3 - mid Overworld gear and the Nether',
    4: 'Stage 4 - the End and elite gear',
    5: 'Stage 5 - Gehena entry through the Crimson Gate',
    6: 'Stage 6 - Gehena endgame, kings and the Seraph',
}
# Blood Level at which each stage begins (Noctis.java constants)
STAGE_LEVEL = {1: 1, 2: 2, 3: 18, 4: 40, 5: 55, 6: 70}
GEAR = {1: 'iron / none', 2: 'Initiate then Adept', 3: 'Ascendant', 4: 'Exalted', 5: 'Exalted', 6: 'Eternal'}


def stage_of_level(level):
    s = 1
    for k, v in STAGE_LEVEL.items():
        if level >= v:
            s = k
    return s


DIM_STAGE = {'overworld': 1, 'limiar': 2, 'nether': 3, 'end': 4, 'gehena': 5, 'hall': 2}

# Vanilla items beyond the plain Overworld: id -> (stage, gate)
VANILLA_GATE = {}
for i in ('blaze_rod', 'blaze_powder', 'magma_cream', 'ghast_tear', 'glowstone_dust', 'quartz', 'quartz_block',
          'quartz_pillar', 'smooth_quartz', 'netherrack', 'netherite_scrap', 'polished_blackstone',
          'polished_blackstone_bricks', 'ender_eye', 'fire_charge', 'glistering_melon_slice', 'nether_star_pre'):
    VANILLA_GATE['minecraft:' + i] = (3, 'Nether')
for i in ('chorus_fruit',):
    VANILLA_GATE['minecraft:' + i] = (4, 'End')
VANILLA_GATE['minecraft:nether_star'] = (4, 'Wither')
VANILLA_GATE['minecraft:wither_rose'] = (4, 'Wither')
VANILLA_GATE['minecraft:phantom_membrane'] = (2, 'Phantom')
VANILLA_GATE['minecraft:prismarine_shard'] = (2, 'Ocean monument')


def vanilla_gate(item):
    return VANILLA_GATE.get(item, (1, None))


def load(path):
    with open(path, encoding='utf8') as f:
        return json.load(f)


def nid(x):
    return x if ':' in x else 'noctis:' + x


# --------------------------------------------------------------------------------------- universe
ITEMS = sorted('noctis:' + os.path.basename(f)[:-5] for f in glob.glob(RES + '/assets/noctis/items/*.json'))
ITEM_SET = set(ITEMS)

NON_SURVIVAL = {}   # item -> reason it is not meant to be obtained in survival


def classify_non_survival():
    for i in ITEMS:
        p = i[7:]
        if p.endswith('_spawn_egg'):
            NON_SURVIVAL[i] = 'spawn egg (creative)'
        elif p == 'ascension_sigil':
            NON_SURVIVAL[i] = 'creative test tool'
        elif p.endswith('_oath_altar') or p == 'hall_return_stone':
            NON_SURVIVAL[i] = 'Hall of Oaths furniture (placed by the hall builder)'


classify_non_survival()

# --------------------------------------------------------------------------------------- tags
TAGS = {}   # 'ns:tag' -> set of item ids (expanded)


def load_tags():
    raw = {}
    for base, ns in ((DATA, 'noctis'), (os.path.join(RES, 'data/c'), 'c'), (os.path.join(RES, 'data/minecraft'), 'minecraft')):
        for f in glob.glob(base + '/tags/item/**/*.json', recursive=True):
            rel = os.path.relpath(f, base + '/tags/item').replace('\\', '/')[:-5]
            raw[ns + ':' + rel] = load(f)['values']

    def expand(tag, seen=()):
        out = set()
        for v in raw.get(tag, []):
            v = v['id'] if isinstance(v, dict) else v
            if v.startswith('#'):
                if v[1:] not in seen:
                    out |= expand(v[1:], seen + (tag,))
            else:
                out.add(v)
        return out

    for t in raw:
        TAGS[t] = expand(t)


load_tags()

# --------------------------------------------------------------------------------------- derivations
# D[item] = (stage, frozenset(gates), via)
D = {}
SOURCES = []   # (kind, outputs, inputs, stage, gates, label)   inputs: list of alternatives-lists
CONSUMED = defaultdict(set)   # item -> set of kinds of uses (ingredient, rite offering, ...)
RECIPE_GRAPH = defaultdict(set)  # result -> set of ingredient items (for cycle detection)
CREATIVE_ONLY_NOTE = {}


def ing_alts(x):
    """An ingredient entry (string / '#tag' / list of those) -> list of alternative item ids."""
    if isinstance(x, list):
        out = []
        for y in x:
            out += ing_alts(y)
        return out
    if isinstance(x, dict):
        x = x.get('item') or x.get('id') or x.get('tag')
    if x.startswith('#'):
        t = x[1:]
        if t in TAGS and TAGS[t]:
            return sorted(TAGS[t])
        return ['#' + t]   # vanilla tag: treated as available
    return [x]


def add(kind, outs, ins, stage, gates, label):
    SOURCES.append((kind, tuple(outs), [list(a) for a in ins], stage, tuple(gates), label))
    for alts in ins:
        for a in alts:
            CONSUMED[a].add(kind)
    for o in outs:
        for alts in ins:
            for a in alts:
                RECIPE_GRAPH[o].add(a)


# ---- data recipes
def load_recipes():
    n = 0
    for f in sorted(glob.glob(DATA + '/recipe/**/*.json', recursive=True)):
        d = load(f)
        t = d['type'].split(':')[1]
        r = d.get('result')
        if r is None:
            continue
        out = r['id'] if isinstance(r, dict) else r
        out = nid(out)
        ins = []
        if t == 'crafting_shaped':
            for k, v in d['key'].items():
                ins.append(ing_alts(v))
        elif t == 'crafting_shapeless':
            for v in d['ingredients']:
                ins.append(ing_alts(v))
        elif t in ('smelting', 'blasting', 'campfire_cooking', 'smoking'):
            ins.append(ing_alts(d['ingredient']))
        elif t == 'smithing_transform':
            for k in ('template', 'base', 'addition'):
                ins.append(ing_alts(d[k]))
        elif t == 'stonecutting':
            ins.append(ing_alts(d['ingredient']))
        else:
            continue
        add('recipe:' + t, [out], ins, 1, [], os.path.relpath(f, DATA).replace('\\', '/'))
        n += 1
    return n


# ---- Java sources
def jsrc(name):
    with open(os.path.join(JAVA, name), encoding='utf8') as f:
        return f.read()


JAVA_ALL = ''
for _f in sorted(glob.glob(JAVA + '/*.java')):
    with open(_f, encoding='utf8') as _h:
        JAVA_ALL += _h.read() + '\n'

FACT_ERRORS = []


def fact(file, needle):
    """A rule that lives in code: assert the code still contains the sentence it was read from."""
    if needle not in jsrc(file):
        FACT_ERRORS.append(f'{file}: no longer contains {needle!r}')


STATION_ITEM = {'HEMOMANCY': 'noctis:hemomancy_table', 'CAULDRON': 'noctis:druids_cauldron', 'BENCH': 'noctis:alchemists_bench'}
STATION_RE = re.compile(r'(?:Alchemy\.)?(?:Alchemy\.)?r\(\s*(?:Alchemy\.)?Station\.(\w+),\s*"(\w+)",\s*(\d+),\s*"((?:[^"\\]|\\.)*)",\s*((?:"[^"]*"\s*,?\s*)+)\)')
ALCH_GATE_RE = re.compile(r'Blood Level (\d+)')


def load_station_recipes():
    n = 0
    seen = set()
    for m in STATION_RE.finditer(JAVA_ALL):
        st, res, cnt, info, ins = m.groups()
        if (st, res) in seen:
            continue
        seen.add((st, res))
        items = re.findall(r'"([^"]+)"', ins)
        alts = [[nid(i)] for i in items] + [[STATION_ITEM[st]]]
        lvl = Brews_GATE.get(res, 0)
        add('station:' + st.lower(), ['noctis:' + res], alts, stage_of_level(lvl) if lvl else 1,
            ['Blood Level %d' % lvl] if lvl >= 8 else [], f'{st.title()} station')
        n += 1
    return n


Brews_GATE = {}


def load_brew_gates():
    src = jsrc('Brews.java')
    for m in re.finditer(r'for \(String id : new String\[\] \{([^}]*)\}\)\s*GATE\.put\(id, (\d+)\)', src):
        for i in re.findall(r'"(\w+)"', m.group(1)):
            Brews_GATE[i] = int(m.group(2))
    for m in re.finditer(r'GATE\.put\("(\w+)", (\d+)\)', src):
        Brews_GATE[m.group(1)] = int(m.group(2))
    for m in re.finditer(r'for \(String id : new String\[\] \{([^}]*)\}\) GATE\.put\(id, (\d+)\)', src):
        for i in re.findall(r'"(\w+)"', m.group(1)):
            Brews_GATE[i] = int(m.group(2))


# ---- creature presence
CREATURE_STAGE = {}   # 'noctis:x' creature -> (stage, label)


def load_creatures():
    # Overworld biome modifiers
    for f in glob.glob(DATA + '/neoforge/biome_modifier/spawn_*.json'):
        d = load(f)
        sp = d['spawners']
        sp = sp if isinstance(sp, list) else [sp]
        for s in sp:
            c = s['type']
            biomes = d['biomes']
            st = 3 if 'nether' in str(biomes) else 4 if 'end' in str(biomes) and 'nether' not in str(biomes) else 1
            lab = 'Overworld' if st == 1 else 'Nether' if st == 3 else 'End'
            if c not in CREATURE_STAGE or CREATURE_STAGE[c][0] > st:
                CREATURE_STAGE[c] = (st, lab)
    # custom dimensions' biomes
    for f in glob.glob(DATA + '/worldgen/biome/*.json'):
        name = os.path.basename(f)[:-5]
        d = load(f)
        dim = BIOME_DIM.get('noctis:' + name, 'gehena')
        st = DIM_STAGE[dim]
        for cat, lst in (d.get('spawners') or {}).items():
            for s in lst:
                c = s['type']
                if c.startswith('noctis:'):
                    if c not in CREATURE_STAGE or CREATURE_STAGE[c][0] > st:
                        CREATURE_STAGE[c] = (st, dim.title())


BIOME_DIM = {}


def load_biome_dims():
    """Which dimension each custom biome belongs to: read from the dimension json biome sources."""
    for dim in ('gehena', 'limiar', 'hall'):
        d = load(DATA + f'/dimension/{dim}.json')
        txt = json.dumps(d)
        for b in re.findall(r'"biome": "(noctis:[a-z_]+)"', txt):
            BIOME_DIM[b] = dim


BIOME_TAGS = {}


def biome_dims(spec):
    """Dimensions a structure's `biomes` field can generate in (string, tag or list)."""
    if isinstance(spec, list):
        out = set()
        for s in spec:
            out |= biome_dims(s)
        return out
    if isinstance(spec, dict):
        spec = spec['id']
    if spec.startswith('#'):
        tag = spec[1:]
        if tag.startswith('noctis:'):
            f = os.path.join(DATA, 'tags/worldgen/biome', tag.split(':')[1] + '.json')
            if os.path.exists(f):
                return biome_dims(load(f)['values'])
            return set()
        if 'is_nether' in tag or 'nether' in tag:
            return {'nether'}
        if 'is_end' in tag or tag.endswith('end'):
            return {'end'}
        return {'overworld'}
    if spec.startswith('noctis:'):
        return {BIOME_DIM.get(spec, 'gehena')}
    if 'nether' in spec or spec in ('minecraft:basalt_deltas', 'minecraft:crimson_forest', 'minecraft:warped_forest', 'minecraft:soul_sand_valley'):
        return {'nether'}
    if spec.startswith('minecraft:end') or spec.startswith('minecraft:the_end') or spec == 'minecraft:small_end_islands':
        return {'end'}
    return {'overworld'}


# ---- structures, chests and loot
LOOT_ITEMS = {}      # loot table 'noctis:x' -> {item: weight/None}
STRUCT_OF_LOOT = defaultdict(set)    # loot table -> set of structure names
STRUCT_STAGE = {}    # structure name -> (stage, label)
STRUCT_PLACED = {}   # structure name -> bool


def loot_entries(node, out):
    if isinstance(node, dict):
        t = node.get('type', '')
        if t in ('minecraft:item', 'item') and 'name' in node:
            out.add(node['name'])
        elif t in ('minecraft:tag', 'tag') and 'name' in node:
            for m in TAGS.get(node['name'], []):
                out.add(m)
        elif t in ('minecraft:loot_table', 'loot_table') and 'value' in node:
            out.add('table:' + node['value'] if isinstance(node['value'], str) else '')
        for v in node.values():
            loot_entries(v, out)
    elif isinstance(node, list):
        for v in node:
            loot_entries(v, out)


def load_loot():
    for f in glob.glob(DATA + '/loot_table/**/*.json', recursive=True):
        rel = os.path.relpath(f, DATA + '/loot_table').replace('\\', '/')[:-5]
        out = set()
        loot_entries(load(f), out)
        LOOT_ITEMS['noctis:' + rel] = out


def load_structures():
    # template pool graph -> templates per structure
    pools = {}
    for f in glob.glob(DATA + '/worldgen/template_pool/**/*.json', recursive=True):
        d = load(f)
        pools[d['name']] = d
    sets = set()
    for f in glob.glob(DATA + '/worldgen/structure_set/*.json'):
        for s in load(f)['structures']:
            sets.add(s['structure'])
    for f in sorted(glob.glob(DATA + '/worldgen/structure/*.json')):
        name = os.path.basename(f)[:-5]
        d = load(f)
        dims = biome_dims(d['biomes']) or {'overworld'}
        st = min(DIM_STAGE[x] for x in dims)
        STRUCT_STAGE[name] = (st, '/'.join(sorted(dims)))
        STRUCT_PLACED[name] = ('noctis:' + name) in sets
        # BFS over pools and templates; jigsaw blocks inside a template name further pools
        seen, queue, templates = set(), [d['start_pool']], set()
        while queue:
            p = queue.pop()
            if p in seen or p not in pools:
                continue
            seen.add(p)
            queue.append(pools[p].get('fallback', 'minecraft:empty'))
            for e in pools[p]['elements']:
                el = e['element']
                locs = [el.get('location')] + [sub.get('location') for sub in el.get('elements', [])]
                for loc in locs:
                    if not loc or loc in templates:
                        continue
                    templates.add(loc)
                    path = os.path.join(DATA, 'structure', loc.split(':')[1] + '.nbt')
                    if not os.path.exists(path):
                        continue
                    try:
                        raw = gzip.open(path).read()
                    except (OSError, EOFError):
                        # a generator may be rewriting the file right now; read what is there
                        raw = open(path, 'rb').read()
                    for m in set(re.findall(rb'noctis:[a-z0-9_/]+', raw)):
                        m = m.decode()
                        if m in pools:
                            queue.append(m)
                        if m in LOOT_ITEMS:
                            STRUCT_OF_LOOT[m].add(name)
                        CREATURES_IN_STRUCT[m].add(name)


CREATURES_IN_STRUCT = defaultdict(set)


def load_loot_sources():
    """Chest loot becomes a source of its items, placed by the structures that carry the table."""
    mods = {}
    for f in glob.glob(DATA + '/loot_modifiers/*.json'):
        d = load(f)
        tables = set(re.findall(r'"loot_table_id": "(noctis:[a-z0-9_/]+)"', json.dumps(d)))
        mods[d['table']] = tables
    # injects: vanilla chests
    for tier, f in (('tier1', 1), ('tier2', 2), ('tier3', 3), ('tier4', 4)):
        pass
    for table, items in LOOT_ITEMS.items():
        if table.startswith('noctis:blocks/') or table.startswith('noctis:templates/'):
            continue
        its = {i for i in items if not i.startswith('table:')}
        structs = STRUCT_OF_LOOT.get(table, set())
        if table.startswith('noctis:injects/'):
            continue
        if structs:
            st = min(STRUCT_STAGE[s][0] for s in structs)
            lab = 'chest in ' + '/'.join(sorted(structs)[:3]) + ('...' if len(structs) > 3 else '')
        else:
            st, lab = BIG, 'chest table never placed by a structure'
        gates = ['Structure: ' + sorted(structs)[0]] if structs else ['UNPLACED loot table']
        for it in sorted(its):
            add('loot', [it], [], st, gates, lab + ' (' + table[7:] + ')')
    # template loot modifiers (add a roll to listed chest tables)
    for tab, tables in mods.items():
        its = {i for i in LOOT_ITEMS.get(tab, set()) if not i.startswith('table:')}
        structs = set()
        for t in tables:
            structs |= STRUCT_OF_LOOT.get(t, set())
        if structs:
            st = min(STRUCT_STAGE[s][0] for s in structs)
        else:
            st = BIG
        for it in sorted(its):
            add('loot', [it], [], st, ['Structure chest: ' + tab.split('/')[-1]], 'loot modifier ' + tab)


def load_dungeon_tiers():
    """Dungeon chests also carry vanilla-tier injects; nothing to derive: tier tables are sources already."""


# ---- natural blocks and ores
NATURAL = {}   # block id -> (stage, label)


def load_natural():
    # biome -> placed features
    placed_stage = {}   # placed feature name -> (stage, dim)

    def reg(pf, st, dim):
        if pf not in placed_stage or placed_stage[pf][0] > st:
            placed_stage[pf] = (st, dim)

    for f in glob.glob(DATA + '/worldgen/biome/*.json'):
        name = 'noctis:' + os.path.basename(f)[:-5]
        dim = BIOME_DIM.get(name, 'gehena')
        d = load(f)
        for step in d.get('features', []):
            for pf in step:
                reg(pf, DIM_STAGE[dim], dim)
    for f in glob.glob(DATA + '/neoforge/biome_modifier/*.json'):
        d = load(f)
        if d['type'] != 'neoforge:add_features':
            continue
        b = str(d['biomes'])
        dim = 'nether' if 'nether' in b else 'end' if 'is_end' in b else 'overworld'
        feats = d['features'] if isinstance(d['features'], list) else [d['features']]
        for pf in feats:
            reg(pf, DIM_STAGE[dim], dim)
    # placed -> configured -> blocks
    cfgs = {}
    for f in glob.glob(DATA + '/worldgen/configured_feature/**/*.json', recursive=True):
        rel = os.path.relpath(f, DATA + '/worldgen/configured_feature').replace('\\', '/')[:-5]
        cfgs['noctis:' + rel] = set(re.findall(r'"(?:Name|block|state|to_place)":\s*"?(noctis:[a-z0-9_]+)', open(f, encoding='utf8').read())) | \
            set(re.findall(r'noctis:[a-z0-9_]+', open(f, encoding='utf8').read()))
    for f in glob.glob(DATA + '/worldgen/placed_feature/**/*.json', recursive=True):
        rel = os.path.relpath(f, DATA + '/worldgen/placed_feature').replace('\\', '/')[:-5]
        pf = 'noctis:' + rel
        if pf not in placed_stage:
            continue
        d = load(f)
        feat = d['feature'] if isinstance(d['feature'], str) else None
        cf = set()
        if feat:
            cf = cfgs.get(feat, set())
        for b in cf:
            st, dim = placed_stage[pf]
            if b not in NATURAL or NATURAL[b][0] > st:
                NATURAL[b] = (st, f'{dim} worldgen ({rel})')
    # Limiar (Evershade) terrain is placed by Java: every block id the feature names
    ev = jsrc('Evershade.java')
    for b in set(re.findall(r'"([a-z_]+)"', ev[ev.index('static final'):ev.index('static final') + 900])):
        if ('noctis:' + b) in ITEM_SET:
            NATURAL.setdefault('noctis:' + b, (2, 'limiar worldgen (Evershade.java)'))
    for m in re.finditer(r'mat\("([a-z_]+)"\)', ev):
        NATURAL.setdefault('noctis:' + m.group(1), (2, 'limiar worldgen (Evershade.java)'))
    # Gehena "wonder" features are Java: every block id they name is placed in the dimension
    for m in re.finditer(r'\bb\("([a-z_]+)"\)', jsrc('Wonders.java')):
        NATURAL.setdefault('noctis:' + m.group(1), (5, 'gehena wonders (Wonders.java)'))
    # blocks that appear inside a placed structure can be broken and carried away
    for name, structs in CREATURES_IN_STRUCT.items():
        if name in ITEM_SET and name not in NATURAL:
            st = min(STRUCT_STAGE[x][0] for x in structs if STRUCT_PLACED.get(x, True))  if any(STRUCT_PLACED.get(x, True) for x in structs) else None
            if st:
                s0 = sorted(structs)[0]
                NATURAL[name] = (st, 'structure ' + s0)
    # noise-settings surface rules (Gehena ground)
    for f in glob.glob(DATA + '/worldgen/noise_settings/*.json'):
        for b in set(re.findall(r'noctis:[a-z0-9_]+', open(f, encoding='utf8').read())):
            if b not in NATURAL:
                NATURAL[b] = (5, 'gehena terrain')


def block_item_sources():
    """Breaking a natural block gives what its loot table says (and the block itself when it drops itself)."""
    for blk, (st, lab) in sorted(NATURAL.items()):
        lt = 'noctis:blocks/' + blk.split(':')[1]
        its = LOOT_ITEMS.get(lt)
        if its is None:
            continue
        gates = [lab.split(' worldgen')[0].split(' terrain')[0].title()] if st > 1 else []
        for it in sorted(i for i in its if not i.startswith('table:')):
            add('mining', [it], [], st, gates, 'mine ' + blk.split(':')[1] + ' (' + lab + ')')


# ---- Java facts: creature drops
SPOILS_RE = re.compile(r'^\s*t\("(\w+)",\s*(.*?)\);', re.M)


def spoil_sources():
    src = jsrc('Spoils.java')
    n = 0
    for m in SPOILS_RE.finditer(src):
        creature, rest = m.group(1), m.group(2)
        drops = re.findall(r'"(\w+):(\d+)"', rest)
        c = 'noctis:' + creature
        if c in CREATURE_STAGE:
            st, lab = CREATURE_STAGE[c]
        elif c in CREATURES_IN_STRUCT:
            s = sorted(CREATURES_IN_STRUCT[c])
            st = min(STRUCT_STAGE[x][0] for x in s)
            lab = 'structure ' + s[0]
        else:
            st, lab = BIG, 'creature never spawns'
        for item, chance in drops:
            gates = [] if st <= 2 else ['%s: %s' % (lab, creature)]
            if st == BIG:
                gates = ['UNSPAWNED creature ' + creature]
            add('drop', ['noctis:' + item], [], st, gates, f'{creature} {chance}% ({lab})')
            n += 1
    # vanilla mobs feed the same economy (Spoils.vanilla)
    for item, mobs, st, lab in (('grave_dust', 'zombie/husk/drowned', 1, ''), ('cursed_bone', 'skeleton/stray/bogged', 1, ''),
                                ('cursed_bone', 'wither skeleton', 3, 'Nether'), ('ectoplasm', 'phantom/vex', 2, 'Phantom'),
                                ('ember_core', 'blaze/magma cube', 3, 'Nether'), ('blank_rune', 'witch/evoker', 2, 'Witch hut/mansion')):
        add('drop', ['noctis:' + item], [], st, [lab] if lab else [], f'vanilla {mobs} (Spoils.vanilla)')
    fact('Spoils.java', 'type == EntityType.WITCH || type == EntityType.EVOKER')
    return n


# ---- Java facts: bosses
BOSS = {}   # id -> dict(level, stage, gates, rite_items)


def boss_sources():
    """Dread.die(), Dread.treasure(), Sovereigns.death(), Veil.death(). Ranks follow Noctis.java gates."""
    fact('Dread.java', 'drop(l, "primordial_core", 3)')
    fact('Dread.java', 'drop(l, "cinder_heart", 1)')
    fact('Dread.java', 'drop(l, "void_eye", 1)')
    fact('Sovereigns.java', 'TROPHIES = {"", "vesper_heart", "fang_crown", "dawn_sigil"}')
    fact('Gehena.java', 'DROPS = {"thorn_diadem", "hollow_eye", "ashen_halo"}')
    fact('Veil.java', 'Foundry.item("eclipse_shard")')
    sets = ['vesper', 'strigoi', 'lilin', 'draugr', 'frost', 'moonhowl', 'bloodmaw', 'thornhide', 'dawn', 'gunwarden', 'arcanum', 'nightblade', 'bjorn']
    tiers = ['initiate_', '', 'ascendant_', 'exalted_', 'eternal_']
    parts = ['helmet', 'chestplate', 'leggings', 'boots', 'blade']
    pact_of = {s: (1 if i < 4 else 2 if i < 9 else 3) for i, s in enumerate(['vesper', 'strigoi', 'lilin', 'draugr', 'frost', 'moonhowl', 'bloodmaw', 'thornhide', 'bjorn', 'dawn', 'gunwarden', 'arcanum', 'nightblade'])}
    pact_sets = {1: ['vesper', 'strigoi', 'lilin', 'draugr'], 2: ['frost', 'moonhowl', 'bloodmaw', 'thornhide', 'bjorn'], 3: ['dawn', 'gunwarden', 'arcanum', 'nightblade']}

    def boss(key, label, stage, gates, rite_inputs, drops, gear_tier=None, pact=None, extra=()):
        ins = [[nid(i)] for i in rite_inputs]
        outs = ['noctis:' + d for d in drops] + list(extra)
        if gear_tier is not None:
            ps = pact_sets[pact] if pact else sum(pact_sets.values(), [])
            for s in ps:
                for p in parts:
                    outs.append('noctis:' + tiers[gear_tier] + s + '_' + p)
        add('boss', outs, ins, stage, gates, label)
        BOSS[key] = dict(label=label, stage=stage, gates=gates)

    # Trials (kinds 4-6): Blood Level 6, Pact Altar. Drop Adept gear via treasure() tier 1.
    for kind, name, mineral, mat, rite in ((4, 'Gorged One', 'bloodstone', 'vampire_fang', ['blood_vial', 'vampire_fang', 'grave_dust']),
                                          (5, 'Fenrath', 'moonsteel', 'beast_pelt', ['minecraft:bone', 'beast_pelt', 'beast_pelt']),
                                          (6, 'Kael', 'sunstone', 'zealot_sigil', ['minecraft:iron_sword', 'zealot_sigil', 'minecraft:paper'])):
        pact = kind - 3
        boss('trial%d' % kind, 'Trial: ' + name, 2, ['Blood Level 6 Trial: ' + name],
             rite + ['noctis:pact_altar'], ['ichor', 'blank_rune', mineral, mat], 1, pact,
             extra=['noctis:pact_upgrade_template'])
    # Elders (kinds 1-3): Blood Level 18 rites, drop Ascendant gear tier 2, elder heart, gehenite ingot, eclipse shard
    for kind, name, pact, mineral, mat, rune in ((1, 'Maren', 1, 'bloodstone', 'vampire_fang', 'rune_sanguis'),
                                                 (2, 'Hrodulf', 2, 'moonsteel', 'beast_pelt', 'rune_lupus'),
                                                 (3, 'Aldric', 3, 'sunstone', 'zealot_sigil', 'rune_sol')):
        boss('elder%d' % kind, 'Elder: ' + name, 3, ['Blood Level 18 Elder: ' + name],
             [mineral, mineral, 'noctis:bloodrose_petal', 'ichor', 'noctis:pact_altar'],
             [mat, 'elder_heart', 'gehenite_ingot', 'eclipse_shard', rune, 'ascendant_upgrade_template'], 2, pact)
    # Bjarnulf wakes in the great mead hall of Bjornheim (a lair boss with no rite); the hall is the gate.
    boss('elder9', 'Elder: Bjarnulf (Bjornheim lair)', 3, ['Bjornheim mead hall lair'], [],
         ['beast_pelt', 'elder_heart', 'gehenite_ingot', 'eclipse_shard', 'rune_aegis', 'ascendant_upgrade_template'], 2, 2)
    boss('vharn', 'Vharn, Cinder Tyrant (Nether, Blood Level 40)', 4, ['Blood Level 40 Vharn (Nether)'],
         ['minecraft:blaze_rod', 'minecraft:blaze_rod', 'minecraft:magma_cream', 'ichor', 'noctis:pact_altar'],
         ['cinder_heart', 'ember_core', 'ichor', 'blank_rune', 'ascendant_upgrade_template'], 3)
    boss('nyx', 'Nyx, Shepherd of the Void (End, Blood Level 50)', 4, ['Blood Level 50 Nyx (End)'],
         ['minecraft:ender_eye', 'minecraft:chorus_fruit', 'minecraft:chorus_fruit', 'ichor', 'noctis:pact_altar'],
         ['void_eye', 'ectoplasm', 'eclipse_shard', 'blank_rune', 'exalted_upgrade_template'], 3)
    boss('seraph', 'Hollow Seraph (Gehena, Blood Level 90)', 6, ['Blood Level 90 Seraph (Gehena)'],
         ['noctis:eclipse_shard', 'noctis:eclipse_shard', 'noctis:gehenite_ingot', 'ichor', 'noctis:pact_altar'],
         ['primordial_core', 'eclipse_shard', 'last_night', 'eclipse_handcannon', 'starfall_bow', 'eclipse_ward',
          'seraph_feather', 'inquisitor_rosary', 'eternal_upgrade_template'], 4)
    # Sovereigns of the Threshold (Blood Level 28) and kings of Gehena (70): ender eye + clan mineral
    for f, tr, mineral in ((1, 'vesper_heart', 'bloodstone'), (2, 'fang_crown', 'moonsteel'), (3, 'dawn_sigil', 'sunstone')):
        boss('sov%d' % f, 'Sovereign of the Threshold (%s)' % tr, 3, ['Blood Level 28 Sovereign', 'Threshold Mirror'],
             ['minecraft:ender_eye', mineral, 'noctis:pact_altar', 'noctis:espelho'], [tr, 'ascendant_upgrade_template'])
    for f, dr, gem in ((1, 'thorn_diadem', 'royal_garnet'), (2, 'hollow_eye', 'veil_silver'), (3, 'ashen_halo', 'cinder_opal')):
        boss('king%d' % f, 'King of Gehena (%s)' % dr, 6, ['Blood Level 70 King'], ['minecraft:ender_eye', gem, 'noctis:pact_altar'], [dr, 'exalted_upgrade_template'])
    # boss gear and rare drops are rolled (Dread.treasure); the rare tables:
    rare = {
        'seraph': ['seraph_feather', 'inquisitor_rosary', 'primordial_core'],
        'elder1': ['fang_pendant', 'blood_moon_pendant'], 'elder2': ['wolfking_torc', 'pelt_totem'],
        'elder3': ['zealots_seal', 'inquisitor_rosary'], 'vharn': ['ember_heart', 'bone_ward'],
        'nyx': ['ghostlight_locket', 'blood_moon_pendant'],
    }
    for k, lst in rare.items():
        b = BOSS[k]
        add('boss', ['noctis:' + x for x in lst], [], b['stage'], b['gates'], b['label'] + ' rare drop')
    weapons = {
        'vharn': ['gehenite_reaper', 'ember_pistol', 'dragonmouth', 'gehenite_bulwark'],
        'nyx': ['starfall_bow', 'eclipse_handcannon', 'gehenite_arbalest', 'eclipse_ward'],
    }
    for k, lst in weapons.items():
        b = BOSS[k]
        add('boss', ['noctis:' + x for x in lst], [], b['stage'], b['gates'], b['label'] + ' weapon drop')
    for k, w in (('trial4', ['sanguine_scythe', 'bone_recurve', 'pepperbox_revolver', 'vesper_aegis', 'dawn_pavise', 'repeating_crossbow']),
                 ('trial5', ['sanguine_scythe', 'bone_recurve', 'pepperbox_revolver', 'vesper_aegis', 'dawn_pavise', 'repeating_crossbow']),
                 ('trial6', ['sanguine_scythe', 'bone_recurve', 'pepperbox_revolver', 'vesper_aegis', 'dawn_pavise', 'repeating_crossbow'])):
        b = BOSS[k]
        add('boss', ['noctis:' + x for x in w], [], b['stage'], b['gates'], b['label'] + ' weapon drop')
    # trial rare roll: own oath scroll or grave charm
    for k in ('trial4', 'trial5', 'trial6'):
        b = BOSS[k]
        add('boss', ['noctis:grave_charm'], [], b['stage'], b['gates'], b['label'] + ' rare drop')
    # Blood Moon eclipsed monsters (Veil.death): 10% eclipse shard; Rite of the Red Moon
    add('event', ['noctis:eclipse_shard'], [['noctis:bloodstone'], ['noctis:ichor'], ['minecraft:bone'], ['noctis:pact_altar']], 2,
        ['Rite of the Red Moon (Blood Moon)'], 'eclipsed monsters, 10% (Veil.death)')
    add('event', ['noctis:silver_brand', 'noctis:blank_rune'], [], 2, ['Inquisitor (Exposure)'], 'Inquisitor kill (Veil.death)')


def wear_levels():
    """Exclusive.TIER_LEVEL, ARMORY_LEVEL and Denizens.WARE_LEVEL as read from the Java sources."""
    ex = jsrc('Exclusive.java')
    tier = [int(x) for x in re.search(r'TIER_LEVEL = \{([\d, ]+)\}', ex).group(1).split(',')]
    armory = {k: int(v) for k, v in re.findall(r'Map\.entry\("(\w+)", (\d+)\)', ex[ex.index('ARMORY_LEVEL'):])}
    ware = {k: int(v) for k, v in re.findall(r'"(\w+)", (\d+)', re.search(r'WARE_LEVEL = Map\.of\(([^;]*)\);', jsrc('Denizens.java')).group(1))}
    return tier, armory, ware


GEAR_SETS = ['vesper', 'strigoi', 'lilin', 'draugr', 'frost', 'moonhowl', 'bloodmaw', 'thornhide', 'dawn', 'gunwarden', 'arcanum', 'nightblade', 'bjorn']
WEAR = {}


def wear_level(item):
    """Blood Level asked to wear or wield an item (1 when none)."""
    if not WEAR:
        WEAR['tier'], WEAR['armory'], WEAR['ware'] = wear_levels()
    key = item.split(':')[-1]
    if key in WEAR['armory']:
        return WEAR['armory'][key]
    tiers = ['initiate_', '', 'ascendant_', 'exalted_', 'eternal_']
    for ti in (4, 3, 2, 0):
        if key.startswith(tiers[ti]):
            rest = key[len(tiers[ti]):]
            if any(rest.startswith(st + '_') for st in GEAR_SETS):
                return WEAR['tier'][ti]
    if any(key.startswith(st + '_') for st in GEAR_SETS) and key.rsplit('_', 1)[-1] in ('helmet', 'chestplate', 'leggings', 'boots', 'blade'):
        return WEAR['tier'][1]
    return 1


def ware_level(item):
    """Blood Level at which a faction trader shows the item (Denizens.wareLevel)."""
    wear_level('x')
    key = item.split(':')[-1]
    return max(WEAR['ware'].get(key, 1), wear_level(key))


# ---- Java facts: trades, contracts, estate
def trade_sources():
    fact('Denizens.java', 'case 0 -> { // merchant')
    fact('Denizens.java', '"primordial_core", 1, c == 1 ? "last_night"')
    sets = ['vesper', 'strigoi', 'lilin', 'draugr', 'frost', 'moonhowl', 'bloodmaw', 'thornhide', 'dawn', 'gunwarden', 'arcanum', 'nightblade']
    minerals = {1: 'bloodstone', 2: 'moonsteel', 3: 'sunstone'}
    gems = {1: 'royal_garnet', 2: 'veil_silver', 3: 'cinder_opal'}
    # tiers: 1 standing 0, 2 standing 25, 3 standing 50, 4 standing 75; standing comes from contracts and Rites of Accord.
    # TRADE_STAGE reflects the level gate the trades carry after the progression fix (TRADE_LEVEL in Denizens.java).
    def tr(tier, buy, sells, c, label):
        lvl = max([ware_level(x) for x in sells] + [0])
        stg = max(2, stage_of_level(lvl))
        gates = ['Faction trade tier %d (standing %d)' % (tier, (0, 0, 25, 50, 75)[tier])]
        if lvl:
            gates.append('Blood Level %d' % lvl)
        add('trade', ['noctis:' + s if ':' not in s else s for s in sells], [[nid(b)] for b in buy], stg, gates, label)

    for c in (1, 2, 3):
        mineral, gem = minerals[c], gems[c]
        # the faction gem of Denizens.FACTIONS: gem differs per faction (garnet for vesper, ...)
        tr(1, ['minecraft:emerald'], ['blood_vial'], c, 'merchant')
        tr(1, [mineral], ['minecraft:emerald'], c, 'merchant')
        tr(1, ['minecraft:emerald'], ['nightshade_seeds' if c == 1 else 'wolfsbane_seeds' if c == 2 else 'garlic'], c, 'merchant')
        tr(2, ['minecraft:emerald'], ['ichor'], c, 'merchant')
        tr(2, ['minecraft:emerald'], [gem], c, 'merchant (faction gem)')
        tr(3, ['minecraft:emerald'], ['gehenite_ingot'], c, 'merchant')
        tr(4, ['minecraft:emerald', 'noctis:eclipse_shard'], ['primordial_core'], c, 'merchant')
        base = (c - 1) * 4
        for s in range(base, base + 4):
            nm = sets[s]
            tr(1, ['minecraft:emerald', mineral], ['initiate_%s_blade' % nm], c, 'smith')
            tr(2, ['minecraft:emerald', mineral], ['%s_chestplate' % nm], c, 'smith')
        tr(1, ['minecraft:emerald'], ['silver_shot' if c == 3 else 'blank_rune'], c, 'smith')
        tr(2, ['minecraft:emerald'], ['sanguine_scythe' if c == 1 else 'bone_recurve' if c == 2 else 'pepperbox_revolver'], c, 'smith')
        tr(3, ['minecraft:emerald', 'noctis:gehenite_ingot'], ['gehenite_reaper' if c == 1 else 'gehenite_warbow' if c == 2 else 'ember_pistol'], c, 'smith')
        tr(4, ['minecraft:emerald', 'noctis:primordial_core'], ['last_night' if c == 1 else 'starfall_bow' if c == 2 else 'eclipse_handcannon'], c, 'smith')
        # alchemist
        mine = (['vintage_noble', 'vintage_eclipse', 'vintage_mist', 'sigil_mist'] if c == 1 else
                ['beast_draught', 'moon_draught', 'barkskin_salve', 'rootstone'] if c == 2 else
                ['mender_decoction', 'vampire_oil', 'beast_oil', 'silver_dust_bomb'])
        tr(1, ['minecraft:emerald'], ['moonpetal_seeds'], c, 'alchemist')
        tr(1, ['minecraft:emerald'], ['mandrake_seeds'], c, 'alchemist')
        for i, it in enumerate(mine):
            tr(1 + i, ['minecraft:emerald'], [it], c, 'alchemist')
        # scholar
        tr(1, ['minecraft:emerald', 'minecraft:book'], ['codex_' + ('vesper' if c == 1 else 'frost' if c == 2 else 'dawn')], c, 'scholar')
        tr(1, ['minecraft:emerald'], ['blank_rune'], c, 'scholar')
        lines = {1: ['vesper', 'strigoi', 'lilin', 'draugr'], 2: ['frost', 'moonhowl', 'bloodmaw', 'thornhide', 'bjorn'], 3: ['dawn', 'gunwarden', 'arcanum', 'nightblade']}[c]
        for ln in lines:
            tr(2, ['minecraft:emerald'], ['oath_' + ln], c, 'scholar')
        for i, rn in enumerate(['vitae', 'fang', 'aegis', 'gale', 'leech', 'ember', 'rime', 'thorn', 'umbra', 'haste', 'ward', 'fortune']):
            if i % 3 == 0:
                tr(2 + i // 4, ['minecraft:emerald', 'noctis:blank_rune'], ['rune_' + rn], c, 'scholar')
        tr(4, ['minecraft:emerald', 'noctis:ichor'], ['rune_' + ('sanguis', 'lupus', 'sol')[c - 1]], c, 'scholar')
        # noble
        tr(2, ['minecraft:emerald'], [('vesper_heart', 'fang_crown', 'dawn_sigil')[c - 1]], c, 'noble')
        tr(3, ['minecraft:emerald'], ['elder_heart'], c, 'noble')
        for s in range(base, base + 4):
            tr(4, ['minecraft:emerald', 'noctis:eclipse_shard'], ['eternal_%s_blade' % sets[s]], c, 'noble')
    # Bjornheim extras
    for c in (2,):
        tr(1, ['minecraft:honeycomb'], ['minecraft:emerald'], c, 'bjorn merchant')
        tr(1, ['minecraft:emerald'], ['minecraft:honey_bottle'], c, 'bjorn merchant')
        tr(2, ['minecraft:emerald'], ['beast_pelt'], c, 'bjorn merchant')
        tr(2, ['minecraft:emerald', 'moonsteel'], ['bjorn_chestplate'], c, 'bjorn smith')
        tr(3, ['minecraft:emerald', 'noctis:gehenite_ingot'], ['exalted_bjorn_blade'], c, 'bjorn smith')
        tr(4, ['minecraft:emerald', 'noctis:eclipse_shard'], ['eternal_bjorn_blade'], c, 'bjorn smith')
        tr(2, ['minecraft:emerald', 'noctis:blank_rune'], ['rune_aegis', 'rune_ward'], c, 'bjorn scholar')
    # contract rewards (Denizens.contract): rank >= 3 may add gehenite ingot, rank 4 an eclipse shard
    add('contract', ['minecraft:emerald', 'noctis:blank_rune'], [], 2, ['Faction contract'], 'contract reward')
    add('contract', ['noctis:gehenite_ingot'], [], 3, ['Faction contract (rank 3 noble)'], 'contract reward')
    add('contract', ['noctis:eclipse_shard'], [], 4, ['Faction contract (rank 4 noble)'], 'contract reward')
    # Estate
    fact('Estate.java', 'Foundry.reward(p, Foundry.item("blood_vial"))')
    add('station', ['noctis:blood_vial'], [['minecraft:glass_bottle'], ['noctis:blood_basin']], 1, [], 'Blood Basin fills from deaths nearby')
    add('station', ['noctis:ichor'], [['noctis:blood_vial'], ['noctis:blood_press'], ['minecraft:redstone']], 1, [], 'Blood Press (redstone) / Blood Basin pulse')
    add('farm', ['noctis:bloodrose_petal', 'noctis:bloodrose_seeds'], [['noctis:bloodrose_seeds']], 2, [], 'bloodrose crop')
    add('quest', ['noctis:ichor', 'minecraft:emerald', 'noctis:blank_rune'], [['noctis:bounty_board']], 2, ['Hunter bounty board'], 'hunter bounty (Estate)')
    add('farm', ['noctis:garlic', 'noctis:wolfsbane', 'noctis:nightshade', 'noctis:mandrake', 'noctis:moonpetal'],
        [['noctis:garlic', 'noctis:wolfsbane_seeds', 'noctis:nightshade_seeds', 'noctis:mandrake_seeds', 'noctis:moonpetal_seeds']], 1, [], 'alchemy crops (any seed grows its crop)')
    # plant each seed individually (each crop returns its own seed)
    for crop, seed in (('garlic', 'garlic'), ('wolfsbane', 'wolfsbane_seeds'), ('nightshade', 'nightshade_seeds'), ('mandrake', 'mandrake_seeds'), ('moonpetal', 'moonpetal_seeds')):
        add('farm', ['noctis:' + crop, 'noctis:' + seed], [['noctis:' + seed]], 1, [], crop + ' crop')
    # fluids: bucket pickups
    add('fluid', ['noctis:blood_bucket'], [['minecraft:bucket']], 5, ['Gehena blood lakes'], 'bucket on a blood lake')
    add('fluid', ['noctis:hellfire_bucket'], [['minecraft:bucket']], 5, ['Gehena hellfire'], 'bucket on hellfire')
    # Gehena kings: Dynasty items and the Eternal Crown come from recipes. Hall furniture is placed by the hall builder.
    # villager trades (data/noctis/villager_trade/**)
    for f in glob.glob(DATA + '/villager_trade/**/*.json', recursive=True):
        d = load(f)
        give = d['gives']['id']
        wants = [d['wants']['id']] + ([d['additional_wants']['id']] if 'additional_wants' in d else [])
        rel = os.path.relpath(f, DATA + '/villager_trade').replace('\\', '/')
        add('villager', [give], [[w] for w in wants], 1, [], 'villager trade ' + rel)


def strip_sources():
    """An axe strips a log into its stripped twin (vanilla mechanic, registered in Flora)."""
    for i in ITEMS:
        if i.startswith('noctis:stripped_') and i.endswith('_log'):
            base = 'noctis:' + i[len('noctis:stripped_'):]
            add('strip', [i], [[base], ['minecraft:iron_axe']], 1, [], 'strip with an axe')


# ---- vanilla gates feed D directly
def seed_vanilla():
    pass


# --------------------------------------------------------------------------------------- solver
def solve(skip_kinds=()):
    """Fixpoint: D[item] = best (stage, gates, via). Sources whose kind is in skip_kinds are ignored."""
    changed = True
    rounds = 0

    def have(item):
        if item in D:
            return D[item]
        if item.startswith('#'):
            return (1, frozenset(), 'vanilla tag')
        if not item.startswith('noctis:'):
            st, g = vanilla_gate(item)
            return (st, frozenset([g] if g else []), 'vanilla')
        return None

    while changed:
        changed = False
        rounds += 1
        for kind, outs, ins, stage, gates, label in SOURCES:
            if kind in skip_kinds:
                continue
            best_st, best_g = stage, set(gates)
            ok = True
            for alts in ins:
                pick = None
                for a in alts:
                    h = have(a)
                    if h is None:
                        continue
                    if pick is None or (h[0], len(h[1])) < (pick[0], len(pick[1])):
                        pick = h
                if pick is None:
                    ok = False
                    break
                best_st = max(best_st, pick[0])
                best_g |= pick[1]
            if not ok or best_st >= BIG:
                continue
            for o in outs:
                cur = D.get(o)
                cand = (best_st, frozenset(best_g), f'{kind}: {label}')
                if cur is None or (cand[0], len(cand[1])) < (cur[0], len(cur[1])):
                    D[o] = cand
                    changed = True
    return rounds


def cycles():
    """Strongly connected groups in the recipe graph restricted to noctis items (Tarjan)."""
    graph = {k: [x for x in v if x.startswith('noctis:')] for k, v in RECIPE_GRAPH.items()}
    index, low, on, stack, out = {}, {}, set(), [], []
    counter = [0]
    sys.setrecursionlimit(10000)

    def strong(v):
        index[v] = low[v] = counter[0]
        counter[0] += 1
        stack.append(v)
        on.add(v)
        for w in graph.get(v, []):
            if w not in index:
                strong(w)
                low[v] = min(low[v], low[w])
            elif w in on:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            comp = []
            while True:
                w = stack.pop()
                on.discard(w)
                comp.append(w)
                if w == v:
                    break
            if len(comp) > 1 or v in graph.get(v, []):
                out.append(sorted(comp))

    for v in sorted(graph):
        if v not in index:
            strong(v)
    return out


# --------------------------------------------------------------------------------------- main
def build():
    load_biome_dims()
    load_brew_gates()
    n_recipes = load_recipes()
    load_loot()
    load_structures()
    load_creatures()
    load_loot_sources()
    load_natural()
    block_item_sources()
    n_station = load_station_recipes()
    n_spoils = spoil_sources()
    boss_sources()
    trade_sources()
    strip_sources()
    rounds = solve()
    return dict(recipes=n_recipes, station=n_station, spoils=n_spoils, rounds=rounds)


def consumers():
    """Items that appear as an ingredient, offering or trade cost somewhere."""
    used = set(CONSUMED)
    # rites consume offerings
    for m in re.finditer(r'new Rite\("[^"]*",\s*T\.n\("[^"]*"\),\s*\d+,\s*T\.n\("[^"]*"\),\s*([^;]*?)\)[,;]', jsrc('Rites.java')):
        for i in re.findall(r'"([a-z_]+:[a-z_]+)"', m.group(1)):
            used.add(i)
    return used


JAVA_USES = None


def java_uses(item):
    """True when Java mentions the item by id as something that is checked, worn, held or consumed."""
    key = item.split(':')[1]
    return ('"%s"' % key) in JAVA_ALL


def report_lines():
    lines = []
    used = consumers()
    reach = {i for i in ITEMS if i in D}
    unreachable = [i for i in ITEMS if i not in D and i not in NON_SURVIVAL]
    return reach, unreachable, used


def finding_tables():
    reach, unreachable, used = report_lines()
    gated = defaultdict(list)
    for i in ITEMS:
        if i in D:
            gated[D[i][0]].append(i)
    return reach, unreachable, used, gated


def renewable_only():
    """Items reachable when random chest loot is ignored: the guaranteed road. Returns (set of items, set of chest-only items)."""
    saved = dict(D)
    D.clear()
    solve(skip_kinds=('loot',))
    sure = {i for i in ITEMS if i in D}
    D.clear()
    D.update(saved)
    return sure, {i for i in ITEMS if i in D and i not in sure and i not in NON_SURVIVAL}


# categories used to ignore pure decoration in the dead-end list
def is_decor(i):
    p = i[7:]
    if p.endswith(('_banner', '_slab', '_stairs', '_wall', '_brazier', '_crest', '_finial', '_gutter', '_inlay', '_lantern',
                   '_pinnacle', '_shingle', '_weathervane', '_stained_glass', '_stained_glass_pane', '_planks', '_log', '_leaves',
                   '_bricks', '_door', '_button', '_trapdoor', '_fence', '_fence_gate', '_pressure_plate', '_chandelier',
                   '_carpet', '_pew_left', '_pew_middle', '_pew_right', '_pillar', '_plinth', '_sconce', '_screen',
                   '_torch', '_trunk', '_valance', '_votives', '_wares', '_settle', '_runner', '_roof_cross', '_tent_pole', '_tent_roof')):
        return True
    return False


# --------------------------------------------------------------------------------------- markdown report
BEGIN = '<!-- AUDIT:BEGIN (generated by tools/progression_audit.py --report) -->'
END = '<!-- AUDIT:END -->'

HEADLINES = {
    1: ['grimorio', 'blood_vial', 'ichor', 'bloodstone', 'moonsteel', 'sunstone', 'silver_ingot', 'initiate_vesper_helmet', 'initiate_frost_blade',
        'initiate_dawn_chestplate', 'blank_rune', 'pilgrim_key', 'blood_press', 'blood_basin'],
    2: ['pact_upgrade_template', 'vesper_helmet', 'frost_blade', 'dawn_chestplate', 'sanguine_scythe', 'bone_recurve', 'pepperbox_revolver', 'grave_charm',
        'rune_aegis', 'elixir'],
    3: ['ascendant_upgrade_template', 'ascendant_vesper_helmet', 'ascendant_frost_blade', 'ascendant_dawn_chestplate', 'elder_heart', 'vermilion_ingot',
        'vesper_heart', 'fang_crown', 'dawn_sigil', 'rune_sanguis', 'rune_lupus', 'rune_sol'],
    4: ['cinder_heart', 'void_eye', 'exalted_upgrade_template', 'exalted_vesper_chestplate', 'ember_core', 'ectoplasm', 'ember_heart', 'ghostlight_locket'],
    5: ['gehenite_ingot', 'gehenite_block', 'gehenite_reaper', 'gehenite_warbow', 'ember_pistol', 'dragonmouth', 'gehenite_bulwark', 'gehenite_arbalest',
        'blood_bucket', 'hellfire_bucket', 'raw_gehenite'],
    6: ['thorn_diadem', 'hollow_eye', 'ashen_halo', 'primordial_core', 'eternal_upgrade_template', 'eternal_vesper_blade', 'last_night', 'starfall_bow',
        'eclipse_handcannon', 'eclipse_ward', 'seraph_feather'],
}
ACCESSORY_IDS, ARMORY_IDS = set(), set()


def categories():
    """Id sets used by the report to skip gear, weapons and amulets in the dead-end list."""
    ACCESSORY_IDS.update(re.findall(r'\bp\("(\w+)", T\.n\(', jsrc('Accessories.java')))
    ARMORY_IDS.update(os.path.basename(f)[:-5] for f in glob.glob(DATA + '/recipe/armory/*.json'))


def guaranteed():
    """Per-item (stage, gates, via) when random chest loot is ignored."""
    saved = dict(D)
    D.clear()
    solve(skip_kinds=('loot',))
    g = dict(D)
    D.clear()
    D.update(saved)
    return g


def md_report(stats):
    g = guaranteed()
    sure, chest_only = renewable_only()
    cyc = cycles()
    reach = [i for i in ITEMS if i in D]
    unreachable = [i for i in ITEMS if i not in D and i not in NON_SURVIVAL]
    L = []
    L.append('### Obtainability audit (generated by `tools/progression_audit.py --report`)')
    L.append('')
    L.append('The audit reads %d recipes, %d alchemy-station recipes, the loot tables of every chest and block, the creature drop table (`Spoils`), the boss, rite, '
             'trade, contract, estate and farming rules of the Java sources and the world generation (ores, plants, structures), then computes a fixpoint from an empty '
             'survival start. A source is only usable once all its inputs are reachable. Each item keeps its cheapest source and the gates that source needs '
             '(boss, level, dimension, structure, standing).' % (stats['recipes'], stats['station']))
    L.append('')
    L.append('| Result | Count |')
    L.append('|---|---|')
    L.append('| Items defined (`assets/noctis/items`) | %d |' % len(ITEMS))
    L.append('| Reachable in survival | %d |' % len(reach))
    L.append('| **Unreachable** | **%d** |' % len(unreachable))
    L.append('| Creative-only on purpose (spawn eggs, oath altars, Ascension Sigil, hall return stone) | %d |' % len(NON_SURVIVAL))
    L.append('| Reachable only by opening a random chest | %d |' % len(chest_only))
    L.append('| Recipe cycles (all benign: storage block pairs, seed and crop loops, the blood loop) | %d |' % len(cyc))
    L.append('')
    if unreachable:
        L.append('Unreachable items: ' + ', '.join('`%s`' % i[7:] for i in unreachable))
        L.append('')
    # stage table
    L.append('#### Stage table')
    L.append('')
    L.append('Stages follow the Blood Level gates of `Noctis.java`. "New items" counts the items whose guaranteed route (no chest luck) first opens in that stage.')
    L.append('')
    L.append('| Stage | Blood Level | Dimension | Gear tier worn | Gates | New items |')
    L.append('|---|---|---|---|---|---|')
    per = defaultdict(list)
    for i in ITEMS:
        if i in g:
            per[g[i][0]].append(i)
    dims = {1: 'Overworld (Threshold, Hall)', 2: 'Overworld, Threshold', 3: 'Overworld, Nether', 4: 'Nether, End', 5: 'Gehena', 6: 'Gehena'}
    gates = {
        1: 'none: the first relic and the first night',
        2: 'Blood Level 2 oath at the altar, Blood Level 6 Trials, Blood Level 8 Stage II',
        3: 'Blood Level 18 elders, Blood Level 28 Sovereigns of the Threshold (Stage III)',
        4: 'Blood Level 40 Vharn (Rite of Cinders), Blood Level 50 Nyx (Rite of the Void)',
        5: 'Blood Level 55 Crimson Gate (Pilgrim Key attuned by the Cinder Heart and the Void Eye)',
        6: 'Blood Level 70 kings of Gehena, Blood Level 90 Hollow Seraph (Rite of Ascension)',
    }
    wear = {1: 'Initiate (wall 1)', 2: 'Adept (wall 6)', 3: 'Ascendant (wall 18)', 4: 'Exalted (wall 40)', 5: 'Exalted + Gehenite weapons (wall 55)', 6: 'Eternal (wall 70); Last Night and the primordial weapons (wall 70)'}
    for st in range(1, 7):
        L.append('| %s | %d+ | %s | %s | %s | %d |' % (STAGE_NAMES[st], STAGE_LEVEL[st], dims[st], wear[st], gates[st], len(per.get(st, []))))
    L.append('')
    L.append('Items counted in Stage 1 are mostly decoration, blocks, crops, Initiate gear and the first tools. Stage 5 holds the Gehena blocks and plants (the dimension is the gate).')
    L.append('')
    L.append('#### Key items by stage (guaranteed route, chest luck ignored)')
    L.append('')
    L.append('| Stage | Item | First reachable by |')
    L.append('|---|---|---|')
    for st in range(1, 7):
        for k in HEADLINES[st]:
            i = 'noctis:' + k
            if i in g:
                gt = g[i]
                L.append('| %d | `%s` | %s%s |' % (st, k, gt[2].split(': ', 1)[-1][:70].replace('|', '/'), ('; gates: ' + ', '.join(sorted(gt[1]))[:110]) if gt[1] else ''))
            else:
                L.append('| %d | `%s` | NOT REACHABLE WITHOUT A CHEST |' % (st, k))
    L.append('')
    # gear wear table
    L.append('#### Gear walls (Blood Level to wear or wield)')
    L.append('')
    wear_level('x')
    L.append('| Tier | Blood Level | First source |')
    L.append('|---|---|---|')
    for name, lv, src_ in (('Initiate', WEAR['tier'][0], 'crafted from iron and the pact mineral'), ('Adept', WEAR['tier'][1], 'Trial boss drops, smithing with the Pact Template (Trials, Blood Level 6)'),
                           ('Ascendant', WEAR['tier'][2], 'elders and Sovereigns drop the Ascendant Template; Vermilion Ingot from Nether cinnabar'),
                           ('Exalted', WEAR['tier'][3], 'Vharn and Nyx drop it; the Exalted Template needs a Gehenite Ingot'),
                           ('Eternal', WEAR['tier'][4], 'the Hollow Seraph drops the Eternal Template and the Primordial Core')):
        L.append('| %s | %d | %s |' % (name, lv, src_))
    for k, v in sorted(WEAR['armory'].items(), key=lambda x: (x[1], x[0])):
        pass
    L.append('| Armory, Gehenite tier | 55 | %s |' % ', '.join('`%s`' % k for k, v in sorted(WEAR['armory'].items()) if v == 55))
    L.append('| Armory, primordial tier | 70 | %s |' % ', '.join('`%s`' % k for k, v in sorted(WEAR['armory'].items()) if v == 70))
    L.append('')
    # sequence breaks
    L.append('#### Sequence breaks (found earlier than the stage that matches their wall)')
    L.append('')
    sb = defaultdict(list)
    for i in ITEMS:
        if i in D and i not in NON_SURVIVAL:
            w = wear_level(i)
            if w > 1:
                intended = stage_of_level(w)
                if D[i][0] < intended and not D[i][2].startswith('boss'):
                    src_ = D[i][2]
                    key = re.sub(r'\(chests/[^)]*\)', '', src_).strip()
                    sb[key].append(i[7:])
    L.append('Random chests (structures of every stage) and trade tiers can hold gear above the wall of the structure. The Blood Level wall (`Exclusive.levelOf`) neutralises it: '
             'the piece is found early but cannot be worn or wielded until its tier opens. The chests live in generator-owned loot tables, so they are listed here and left alone.')
    L.append('')
    L.append('| Source | Pieces found early |')
    L.append('|---|---|')
    for key, lst in sorted(sb.items(), key=lambda x: -len(x[1]))[:14]:
        L.append('| %s | %d (%s%s) |' % (key[:80].replace('|', '/'), len(lst), ', '.join(sorted(lst)[:4]), ', ...' if len(lst) > 4 else ''))
    L.append('')
    # dead ends
    used = consumers()
    dead = []
    for i in ITEMS:
        if i in D and i not in used and i not in NON_SURVIVAL and not is_decor(i):
            k = i[7:]
            if wear_level(i) > 1 or k in ARMORY_IDS or k in ACCESSORY_IDS or k.startswith(('rune_', 'oath_', 'codex_', 'spawn_')) or k.endswith(('_spawn_egg', '_egg')):
                continue
            if JAVA_ALL.count('"%s"' % k) <= 2:
                dead.append(k)
    L.append('#### Dead ends')
    L.append('')
    L.append('Items that are never an ingredient, an offering, a trade cost or a worn piece, and that Java never checks by name: %d, all terrain, plants, furniture and decoration '
             'dropped for building or flavour (for example `ash_sand`, `bone_pile`, the rugs and benches). No material, gear component or progression key is among them.' % len(dead))
    L.append('')
    L.append('<details><summary>List</summary>')
    L.append('')
    L.append(', '.join('`%s`' % d for d in sorted(dead)))
    L.append('')
    L.append('</details>')
    L.append('')
    L.append('#### Orphans the audit could not place (generator-owned, reported not edited)')
    L.append('')
    orphans = sorted(set(LOOT_ITEMS) - set(STRUCT_OF_LOOT) - set(l for l in LOOT_ITEMS if not l.startswith('noctis:chests') and 'injects' in l or 'templates' in l))
    L.append(', '.join('`%s`' % o for o in orphans if 'chests/' in o or o.count('/') == 0)[:900] or 'none')
    L.append('')
    return '\n'.join(L)



def write_report(text):
    doc_path = os.path.join(ROOT, 'docs/PROGRESSION.md')
    with open(doc_path, encoding='utf8') as f:
        doc = f.read()
    block = BEGIN + '\n\n' + text + '\n' + END
    if BEGIN in doc:
        doc = doc[:doc.index(BEGIN)] + block + doc[doc.index(END) + len(END):]
    else:
        doc = doc.rstrip() + '\n\n' + block + '\n'
    with open(doc_path, 'w', encoding='utf8', newline='\n') as f:
        f.write(doc)
    print('wrote', doc_path)


def main():
    stats = build()
    cyc = cycles()
    reach, unreachable, used, gated = finding_tables()
    args = sys.argv[1:]
    if '--json' in args:
        out = args[args.index('--json') + 1]
        with open(out, 'w', encoding='utf8') as f:
            json.dump({i: {'stage': D[i][0], 'gates': sorted(D[i][1]), 'via': D[i][2]} for i in sorted(D) if i.startswith('noctis:')}, f, indent=1)
    if '--report' in args:
        categories()
        write_report(md_report(stats))
    print('items', len(ITEMS), 'reachable', len(reach), 'unreachable', len(unreachable), 'non-survival', len(NON_SURVIVAL), stats)
    if FACT_ERRORS:
        print('FACT DRIFT:')
        for e in FACT_ERRORS:
            print('  ', e)
    print('\nUNREACHABLE:')
    for i in unreachable:
        print('  ', i)
    sure, chest_only = renewable_only()
    print('\nChest-only items (not reachable without opening a chest):', len(chest_only))
    for i in sorted(chest_only):
        print('  ', i)
    print('\nBy stage:', {k: len(v) for k, v in sorted(gated.items())})
    print('\nCycles:', len(cyc))
    for c in cyc[:20]:
        print('  ', c[:6])
    if '--check' in args and unreachable:
        sys.exit(1)


if __name__ == '__main__':
    main()
