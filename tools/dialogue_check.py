"""Cross-checks for the dialogue sources (extends tools/dialogue_lib.py without editing it). See docs/DIALOGUE.md.

  python tools/dialogue_check.py                       whole check: library validation + game ids + flags + editorial lints
  python tools/dialogue_check.py --file PATH           one source file only (a scenes_*.py, tones_*.py or quests_*.py)
  python tools/dialogue_check.py --stats               counts only
  python tools/dialogue_check.py --registry            (re)write docs/DIALOGUE_FLAGS.md from the sources
  python tools/dialogue_check.py --quiet               hide warnings, show errors and the summary
  python tools/dialogue_check.py --reach               list every scene no code path can open (the whole check also fails on a new one)
  python tools/dialogue_check.py --write-pending       rewrite tools/dialogue_src/reach_pending.txt with today's unreachable scenes

Errors (exit 1): anything the library rejects; an art, trait, bloodline, item, faction or quest family id that does not
exist; a ripple or rumour nobody can handle; a flag read that nothing sets (whole check only).
Warnings: flags set but never read, text that looks untranslated, editorial lints (long lines, UI words, em dashes,
gated-option coverage, single-outcome scenes, too many defining choices).

Source modules may export, besides SCENES / TONES / QUESTS:
  CAST    = {slug: (name and title, faction id or 'none', one line)}
  FLAGS   = {flag: 'what it means'}             every flag the file sets
  RIPPLES = {ripple id: 'what the engine must do'}   only ripples that are not the generic set_<flag> / clear_<flag>
  RUMOURS = {rumour id: (en, pt)}               one sentence the rumour tells, as an NPC would say it
"""
import importlib
import importlib.util
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / 'dialogue_src'))
import dialogue_lib as L  # noqa: E402

ROOT = L.ROOT
JAVA = ROOT / 'src/main/java/br/noctis'
ITEMS = ROOT / 'src/main/resources/assets/noctis/items'
SRC = HERE / 'dialogue_src'
REGISTRY = ROOT / 'docs/DIALOGUE_FLAGS.md'

FAMILIES = ['hunt', 'rivalry', 'succession', 'defence', 'amends', 'bounty', 'supply', 'relic', 'masquerade', 'cull', 'escort', 'funeral']
FACTIONS = ['vesper', 'frostfang', 'dawn', 'thorns', 'pale', 'cinder', 'ashen', 'penitent', 'bjorn']
PACT_TONES = ['house', 'pack', 'order']
BOSSES = ['gorged_one', 'dagan', 'oona', 'hesper', 'fenrath', 'kael', 'maren', 'hrodulf', 'aldric', 'bjarnulf', 'lysenne', 'skoll', 'morrow', 'vharn', 'nyx',
          'ilyra', 'vael', 'sareth', 'seraph', 'rada', 'naamah', 'steinar', 'dorcas', 'quell', 'lamb']
BASE_SPEAKERS = {'giver', 'npc', 'nemesis', 'narrator', 'player'}
# Ripples the engine handles by name; set_<flag> and clear_<flag> are generic (the engine sets or clears the named flag).
KNOWN_RIPPLES = {'nemesis_returns', 'succession_resolves', 'witness_talks', 'young_remember'}
# Items another job is adding; not an error yet.
PENDING_ITEMS = {'nemesis_trophy', 'funeral_urn'}
# silver from the wallet, counted in pennies (not an item: Quests.count, take and give read the wallet)
MONEY = 'silver'
MINECRAFT = {
    'emerald', 'iron_ingot', 'gold_ingot', 'diamond', 'bone', 'rotten_flesh', 'bread', 'cooked_beef', 'beef', 'wheat', 'honeycomb',
    'honey_bottle', 'candle', 'paper', 'book', 'feather', 'coal', 'charcoal', 'glass_bottle', 'gunpowder', 'string', 'leather',
    'amethyst_shard', 'lapis_lazuli', 'snowball', 'moss_block', 'copper_ingot', 'ink_sac', 'wither_rose', 'golden_apple', 'torch',
    'lantern', 'arrow', 'redstone', 'glowstone_dust', 'netherite_scrap', 'ender_eye', 'experience_bottle', 'sweet_berries',
    'apple', 'cooked_porkchop', 'cooked_mutton', 'milk_bucket', 'water_bucket', 'bucket', 'iron_sword', 'shield', 'name_tag',
    'lead', 'clock', 'compass', 'spyglass', 'echo_shard', 'blaze_rod', 'ghast_tear', 'nether_star', 'totem_of_undying', 'potion', 'saddle'}
# Slots each quest family can fill (docs/DIALOGUE_FLAGS.md section "Quest slots"). {player} and {fact} are always available.
FAMILY_SLOTS = {
    'hunt': 'nemesis rank place faction npc reward days', 'rivalry': 'nemesis rank place faction npc reward days',
    'succession': 'nemesis rank place faction npc reward days', 'defence': 'place faction npc nemesis count days reward',
    'amends': 'faction npc item count place reward days', 'bounty': 'nemesis rank place faction reward days npc',
    'supply': 'item count place days npc faction reward', 'relic': 'item place npc faction reward days',
    'masquerade': 'place npc days faction reward', 'cull': 'item count place days npc faction reward',
    'escort': 'npc place days faction reward count', 'funeral': 'nemesis place npc faction item reward days'}
TONE_SLOTS = set('player npc place fact faction nemesis rank'.split())
TONE_EXTRA = {'trade_buy': {'item', 'count', 'reward'}, 'trade_sell': {'item', 'count', 'reward'}, 'trade_poor': {'item', 'count', 'reward'},
              'trade_open': {'item', 'count'}, 'work_ask': {'reward', 'days', 'count', 'item'}, 'work_none': {'days'},
              'work_thanks': {'reward', 'item', 'count'}, 'rumour_nemesis': {'nemesis', 'rank'}}
UI_WORDS = [r'\bXP\b', r'\bHP\b', r'cooldown', r'Blood Level', r'level up', r'\bstats?\b', r'skill points?', r'\bNPCs?\b', r'\bbuffs?\b',
            r'\bdebuffs?\b', r'\bspawn', r'quest log', r'\bgame\b', r'\bmenu\b', r'\bclick\b', r'\bplayers?\b', r'\bokay\b', r'\bOK\b']
CLICHES = [r'\badventurers?\b', r'\bhero(es)?\b', r'\bchosen one\b', r'\bdude\b', r'\bguys\b', r'\bawesome\b', r'\bcool\b', r'\blol\b']
EN_IN_PT = re.compile(r'\b(the|you|your|and|with|that|this|have|will|from)\b', re.I)

errors, warnings = [], []


def err(m):
    errors.append(m)


def warn(m):
    warnings.append(m)


# ----------------------------------------------------------------------------------------------------------- game ids
def game_ids():
    def grab(f, pat):
        p = JAVA / f
        return set(re.findall(pat, p.read_text(encoding='utf-8'))) if p.exists() else set()
    arts = grab('Arts.java', r'\ba\(\d,\s*"([a-z_]+)"') | grab('Spellcraft.java', r'\bs\(\w+,\s*"([a-z_]+)"')
    traits = grab('NemesisTraits.java', r'new Trait\("([a-z_]+)"')
    lines = grab('Bloodline.java', r'new Line\("([a-z_]+)"')
    items = {p.stem for p in ITEMS.glob('*.json')} if ITEMS.exists() else set()
    return arts, traits, lines, items


ARTS, TRAITS, LINES, ITEM_IDS = game_ids()


def check_item(where, ref):
    ns, _, name = ref.partition(':')
    if not name:
        err(f'{where}: item {ref!r} needs a namespace')
    elif ns == 'minecraft':
        if name not in MINECRAFT:
            err(f'{where}: minecraft:{name} is not in the allow-list of dialogue_check.py')
    elif ns == 'noctis':
        if name not in ITEM_IDS and name not in PENDING_ITEMS and name != MONEY:
            err(f'{where}: noctis:{name} does not exist in assets/noctis/items')
    else:
        err(f'{where}: unknown namespace {ns!r}')


# ----------------------------------------------------------------------------------------------------------- loading
def load_module(path):
    path = Path(path).resolve()
    name = path.stem
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def load(files):
    scripts, tones, quests, meta = [], {}, {}, []
    for f in files:
        mod = load_module(f)
        info = dict(file=Path(f).name, scenes=getattr(mod, 'SCENES', []), CAST=getattr(mod, 'CAST', {}), FLAGS=getattr(mod, 'FLAGS', {}),
                    RIPPLES=getattr(mod, 'RIPPLES', {}), RUMOURS=getattr(mod, 'RUMOURS', {}))
        scripts += info['scenes']
        for tone, d in getattr(mod, 'TONES', {}).items():
            tones.setdefault(tone, {}).update({t: [L.T(v) for v in vs] for t, vs in d.items()})
            info.setdefault('tones', {}).setdefault(tone, {}).update(d)
        for fam, d in getattr(mod, 'QUESTS', {}).items():
            for tone, parts in d.items():
                quests.setdefault(fam, {}).setdefault(tone, {}).update({p: [L.T(v) for v in vs] for p, vs in parts.items()})
        meta.append(info)
    return scripts, tones, quests, meta


# ----------------------------------------------------------------------------------------------------------- text lints
def sentences(text):
    t = re.sub(r'\.\.\.|…', ',', text)
    t = re.sub(r'\b(Mr|Mrs|Dr|St|Sr|Jr)\.', r'\1', t)
    return [s for s in re.split(r'(?<=[.!?])["\']?\s+', t) if len(s.split()) >= 4]


def lint_text(where, t, maxsent=3, ui_ok=False, kind='line'):
    en, pt = t
    en_plain = re.sub(r'\{[a-z]+\}', 'X', en)
    for x, lang in ((en, 'en'), (pt, 'pt')):
        if '—' in x or '–' in x:
            warn(f'{where}: {lang} has a dash (use commas, periods or semicolons)')
        if '"' in x and kind != 'quote':
            warn(f'{where}: {lang} has straight double quotes (use none: speech is already speech)')
    if kind == 'line' and len(sentences(en)) > maxsent:
        warn(f'{where}: {len(sentences(en))} sentences (max {maxsent})')
    for pat in CLICHES:
        if re.search(pat, en, re.I):
            warn(f'{where}: cliche or modern word {pat!r}')
    if not ui_ok:
        for pat in UI_WORDS:
            if re.search(pat, en_plain):
                warn(f'{where}: game/UI word {pat!r} outside a teacher scene')
    if en == pt and len(en) > 14 and re.search(r'[a-z]{3}', en):
        warn(f'{where}: pt is identical to en')
    if EN_IN_PT.search(pt) and en != pt:
        warn(f'{where}: pt contains English words ({EN_IN_PT.search(pt).group(0)!r})')
    if re.search(r'Mascarada', pt):
        warn(f'{where}: use "a Máscara" (not Mascarada)')


# ----------------------------------------------------------------------------------------------------------- scripts
def cond_parts(c):
    c = c.lstrip('!')
    kind, _, rest = c.partition(':')
    return kind, rest


def check_scripts(scripts, speakers, rumours, flags):
    """Domain checks of scenes. Fills flags = {'set': {flag: [where]}, 'read': {...}, 'unset': {...}} and returns defining count."""
    scene_ids = {s['id'] for s in scripts}
    defining = 0
    for s in scripts:
        sid = s['id']
        tags = s['tags']
        ui_ok = 'kind:teacher' in tags
        lore = 'kind:elder' in tags or 'lore' in tags or 'kind:teacher' in tags
        sp = s['speaker']
        if sp not in speakers and sp not in BASE_SPEAKERS:
            warn(f'{sid}: speaker {sp!r} is not in any CAST nor a base speaker')
        for tg in tags:
            if tg.startswith('needs:'):
                cond = tg[6:]
                if not any(p.match(cond) for p in L.COND):
                    err(f'{sid}: bad needs tag {tg!r}')
                k, rest = cond_parts(cond)
                if k == 'flag':
                    flags['read'][rest].append(f'{sid}(tag)')
                _cond_ids(f'{sid} tag', cond, scene_ids)
            elif tg.startswith('boss:') and tg[5:] not in BOSSES:
                err(f'{sid}: unknown boss in tag {tg!r}')
            elif tg.startswith('faction:') and tg[8:] not in FACTIONS:
                err(f'{sid}: unknown faction in tag {tg!r}')
        nodes = s['nodes']
        ends, outcomes = set(), set()
        reach, todo = set(), ['start']
        while todo:
            n = todo.pop()
            if n in reach or n not in nodes:
                continue
            reach.add(n)
            nd = nodes[n]
            if nd['end']:
                ends.add(n)
            for o in nd['options']:
                if o['go'] == 'end':
                    outcomes.add((n, tuple(o['do'])))
                else:
                    todo.append(o['go'])
        if not (3 <= len(nodes) <= 12):
            warn(f'{sid}: {len(nodes)} nodes (aim for 3 to 12)')
        if len(ends) + len({o for o in outcomes if o[1]}) < 2:
            warn(f'{sid}: only one outcome (needs options that lead to different results)')
        if not any(o['show'] for n in nodes.values() for o in n['options']):
            warn(f'{sid}: no gated option shown greyed')
        for nid, n in nodes.items():
            w = f'{sid}.{nid}'
            lint_text(w, n['line'], maxsent=5 if lore else 3, ui_ok=ui_ok)
            if n.get('speaker') and n['speaker'] not in speakers and n['speaker'] not in BASE_SPEAKERS:
                warn(f'{w}: node speaker {n["speaker"]!r} unknown')
            for i, o in enumerate(n['options'], 1):
                ow = f'{w}.o{i}'
                lint_text(ow, o['text'], kind='option', ui_ok=ui_ok)
                if o['weight'] == 'defining':
                    defining += 1
                for c in o['cond']:
                    _cond_ids(ow, c, scene_ids)
                    k, rest = cond_parts(c)
                    if k == 'flag':
                        flags['read'][rest].append(ow)
                for e in o['do']:
                    _eff_ids(ow, e, flags, rumours)
    return defining


def _cond_ids(where, c, scene_ids):
    k, rest = cond_parts(c)
    if k == 'art' and rest not in ARTS:
        err(f'{where}: art {rest!r} does not exist (Arts.java, Spellcraft.java)')
    elif k == 'trait' and rest not in TRAITS:
        err(f'{where}: trait {rest!r} does not exist (NemesisTraits.java)')
    elif k == 'line' and rest not in LINES:
        err(f'{where}: bloodline {rest!r} does not exist (Bloodline.java)')
    elif k == 'item':
        check_item(where, rest.rsplit('*', 1)[0])
    elif k == 'quest':
        fam = rest.split('=')[0]
        if fam not in FAMILIES:
            err(f'{where}: quest family {fam!r} unknown')


def _eff_ids(where, e, flags, rumours):
    k, _, rest = e.partition(':')
    if k == 'teach':
        if rest not in ARTS:
            err(f'{where}: teach: art {rest!r} does not exist')
    elif k in ('give', 'take'):
        check_item(where, rest.rsplit('*', 1)[0])
    elif k.startswith('quest.'):
        if rest not in FAMILIES:
            err(f'{where}: quest family {rest!r} unknown (the twelve: {", ".join(FAMILIES)})')
    elif k == 'esteem' and rest.count(':') == 1:
        fac = rest.split(':')[0]
        if fac not in FACTIONS:
            err(f'{where}: esteem faction {fac!r} unknown')
    elif k == 'flag':
        flags['set'][rest].append(where)
    elif k == 'unflag':
        flags['unset'][rest].append(where)
    elif k == 'rumour':
        rumours['used'][rest].append(where)
    elif k == 'ripple':
        _, rid = rest.split('d:', 1)
        rumours['ripples'][rid].append(where)
        if rid.startswith('set_'):
            flags['set'][rid[4:]].append(where + '(ripple)')
        elif rid.startswith('clear_'):
            flags['unset'][rid[6:]].append(where + '(ripple)')


def check_flags(flags, scene_ids, documented, whole):
    engine = re.compile(r'^(boss_(%s)_slain|compact_[a-z]+_bond[1-3]|story_[a-z0-9_]+|vault_(reign|release|mend)|won_[a-z_]+)$' % '|'.join(BOSSES))
    seen = re.compile(r'^seen_([a-z0-9_]+)$')
    for f, where in sorted(flags['read'].items()):
        m = seen.match(f)
        if m:
            if m.group(1) not in scene_ids and whole:
                err(f'flag {f}: scene {m.group(1)!r} does not exist (read in {where[0]})')
            continue
        if engine.match(f):
            continue
        if f not in flags['set'] and whole:
            err(f'flag {f}: read but never set (read in {where[0]}); an author set it elsewhere or it needs the engine')
    echoed = set(importlib.import_module('echo_data').ECHOES)
    for f in sorted(echoed - set(flags['set'])):
        if whole:
            err(f'flag {f}: has an echo in echo_data.py but no scene sets it')
    story = importlib.import_module('story_data')
    for cond in [c for t in story.THREADS for c in t['start'] + [c for st in t['steps'] for c in st['done']]] + [e[2] for e in story.CHRON]:
        echoed |= {a.lstrip('!')[5:] for a in cond.split('|') if 'flag:' in a}
    for f, where in sorted(flags['set'].items()):
        if f not in flags['read'] and f not in echoed and whole and not any(f'"{f}"' in p.read_text(encoding='utf-8') for p in JAVA.glob('*.java')):
            warn(f'flag {f}: set but never read (set in {where[0]})')
        if f not in documented:
            warn(f'flag {f}: not documented in any FLAGS dict (set in {where[0]})')


# ----------------------------------------------------------------------------------------------------------- tones, quests
def check_tone_texts(tones, rumour_topics):
    for tone, topics in tones.items():
        if tone not in FACTIONS + PACT_TONES + ['rumour']:
            warn(f'tone {tone!r} is not one of the known tones')
        for topic, vs in topics.items():
            allowed = TONE_SLOTS | TONE_EXTRA.get(topic, set())
            for i, t in enumerate(vs, 1):
                w = f'tone {tone}.{topic}.{i}'
                lint_text(w, t, maxsent=3, kind='tone')
                bad = (L.slots(t[0]) | L.slots(t[1])) - allowed
                if bad and tone != 'rumour':
                    warn(f'{w}: slots {sorted(bad)} are not provided for this topic')
        if tone in FACTIONS or tone in PACT_TONES:
            have = len(topics)
            need = 20 if tone in FACTIONS else 30
            if have < need:
                warn(f'tone {tone}: {have} topics (target {need})')
            for topic, vs in topics.items():
                if len(vs) < 6:
                    warn(f'tone {tone}.{topic}: {len(vs)} variants (target 6)')
            # lines that are too alike within a topic
            for topic, vs in topics.items():
                starts = Counter(v[0].split(',')[0][:18] for v in vs)
                if starts and starts.most_common(1)[0][1] >= 3:
                    warn(f'tone {tone}.{topic}: three variants open the same way ({starts.most_common(1)[0][0]!r})')


def check_quest_texts(quests):
    target = {'title': 8, 'premise': 8, 'accept': 6, 'progress': 6, 'ready': 6, 'done': 8, 'fail': 6, 'abandon': 4}
    for fam, tones in quests.items():
        if fam not in FAMILIES:
            err(f'quest family {fam!r} is not one of the twelve')
            continue
        allowed = set(FAMILY_SLOTS.get(fam, '').split()) | {'player', 'fact'}
        for tone, parts in tones.items():
            if tone not in PACT_TONES:
                err(f'quest {fam}: tone {tone!r} must be house, pack or order')
            for part, vs in parts.items():
                if part in target and len(vs) < target[part]:
                    warn(f'quest {fam}.{tone}.{part}: {len(vs)} variants (target {target[part]})')
                for i, t in enumerate(vs, 1):
                    w = f'quest {fam}.{tone}.{part}.{i}'
                    lint_text(w, t, maxsent=3 if part != 'title' else 1, kind='quote')
                    bad = (L.slots(t[0]) | L.slots(t[1])) - allowed
                    if bad:
                        err(f'{w}: slots {sorted(bad)} are not provided by the {fam} family')


# ----------------------------------------------------------------------------------------------------------- stats
def stats(scripts, tones, quests):
    nodes = sum(len(s['nodes']) for s in scripts)
    opts = sum(len(n['options']) for s in scripts for n in s['nodes'].values())
    keys = nodes + opts
    keys += sum(1 for s in scripts for n in s['nodes'].values() for o in n['options'] if o['show'])
    keys += sum(1 for s in scripts for n in s['nodes'].values() for o in n['options'] if o['confirm'])
    tone_lines = sum(len(v) for t in tones.values() for v in t.values())
    quest_lines = sum(len(v) for f in quests.values() for t in f.values() for v in t.values())
    print(f'scripts {len(scripts)}, nodes {nodes}, options {opts}, scene text keys {keys}')
    print(f'tones {len(tones)}, topics {sum(len(t) for t in tones.values())}, tone lines {tone_lines}')
    for tone in sorted(tones):
        print(f'  tone {tone}: {len(tones[tone])} topics x {Counter(len(v) for v in tones[tone].values()).most_common(1)[0][0] if tones[tone] else 0} variants')
    print(f'quest families {len(quests)}, quest lines {quest_lines}')
    for fam in sorted(quests):
        n = sum(len(v) for t in quests[fam].values() for v in t.values())
        per = ', '.join(f'{t} {sum(len(v) for v in p.values())}' for t, p in sorted(quests[fam].items()))
        print(f'  {fam}: {n} ({per})')
    weights = Counter(o['weight'] for s in scripts for n in s['nodes'].values() for o in n['options'])
    print('option weights:', dict(weights), '| gated shown:', sum(1 for s in scripts for n in s['nodes'].values() for o in n['options'] if o['show']))
    print('total text keys (scene + tone + quest):', keys + tone_lines + quest_lines)


# ----------------------------------------------------------------------------------------------------------- registry
def write_registry(scripts, meta, flags, rumours, tones):
    cast = {}
    for m in meta:
        cast.update(m['CAST'])
    doc = {}
    for m in meta:
        doc.update(m['FLAGS'])
    ripdoc = {}
    for m in meta:
        ripdoc.update(m['RIPPLES'])
    rumdoc = {}
    for m in meta:
        rumdoc.update(m['RUMOURS'])
    by_scene = defaultdict(list)
    for f, ws in flags['set'].items():
        for w in ws:
            by_scene[f].append(w.split('.')[0].replace('(ripple)', ''))
    reads = defaultdict(list)
    for f, ws in flags['read'].items():
        for w in ws:
            reads[f].append(w.split('.')[0].replace('(tag)', ''))

    def scenes_of(lst):
        u = sorted(set(lst))
        return ', '.join(u[:4]) + (f' (+{len(u) - 4})' if len(u) > 4 else '')

    out = ['# Dialogue registry: flags, ripples, rumours, quest slots and the scene contract',
           '',
           'Generated by `python tools/dialogue_check.py --registry` from `tools/dialogue_src`. This file is the **contract** between the text',
           'and the engine and screens (written by other jobs). Do not edit by hand: change the `FLAGS`, `RIPPLES`, `RUMOURS` and `CAST` dicts',
           'in the source files and regenerate. Status: **text written and validated, engine support not built** (see the engine list below).',
           '',
           '## 1. What the engine must support (the short list)', '',
           '1. **Flags** (`flag:x` / `unflag:x`, conditions `flag:x` / `!flag:x`): a per-player set of strings, saved with the quest data.',
           '2. **Scene selection by tags.** Every scene carries tags. For a named character the engine opens the scene whose `char:<slug>` tag matches',
           '   the NPC, choosing the lowest `arc:<n>` (then variant letter) whose `needs:<condition>` tags all hold and that the player has not',
           '   `seen_`. Variants (`arc:4a`, `arc:4b`) have mutually exclusive `needs:` tags: this is how an NPC reacts to earlier choices',
           '   (a node has one line; the reaction lives in the variant scene).',
           '3. **Automatic flags.** `seen_<scene id>` is set when a scene reaches an end. `boss_<id>_slain` is set on the first kill of a boss',
           f'   (ids: {", ".join(BOSSES)}).',
           '4. **Generic ripples.** `ripple:Nd:set_<flag>` sets `<flag>` N game days later (once, survives restarts); `clear_<flag>` clears it.',
           '   The named ripples below need their own handlers.',
           '5. **Rumours.** `rumour:<id>` makes NPCs of nearby settlements able to tell it as the `{fact}` of their gossip. The retellings are',
           '   the topics of tone `rumour` (`tones_rumours.py`): four variants per rumour id.',
           '6. **Teaching.** `teach:<art id>` is an art lesson from an NPC (the engine applies the `Lessons` rank rule).',
           '7. **Speakers.** `S(id, speaker, ...)`: a character slug from the cast below, or `giver`, `npc`, `nemesis`, `narrator`. A node may override.',
           '',
           '## 2. Tag grammar', '',
           '`char:<slug>` the NPC it belongs to; `faction:<id>`; `arc:<n>[letter]` order inside an arc; `needs:<condition>` (any condition of',
           '`dialogue_lib`); `kind:<arc|chain|elder|boss|limiar|masq|nemesis|teacher|trade>`; `boss:<id>` with `phase:pre|post|leave`; `lore`',
           '(five sentences allowed per line); `trigger:<talk|boss_pre|boss_post|enter_place|nemesis_meet|nemesis_downed|nemesis_defeat>`.', '',
           '## 3. Quest slots by family', '',
           'The engine fills only these slots in the quest texts of each family (`{player}` and `{fact}` always).', '',
           '| Family | Slots | Notes |', '|---|---|---|']
    notes = {'hunt': '{nemesis} the target, {rank} its rank, {npc} the giver', 'rivalry': '{nemesis} the rival whose seat is contested',
             'succession': '{nemesis} the candidate the giver favours, {rank} the empty rank', 'defence': '{nemesis} leads the raid, {count} attackers, {days} until it comes',
             'amends': '{item} {count} the tribute, {npc} the elder to face', 'bounty': '{nemesis} the mark, {reward} the purse',
             'supply': '{item} {count} what is short, {days} the deadline', 'relic': '{item} the relic, {place} where it lies',
             'masquerade': '{npc} the witness or the giver', 'cull': '{item} is the PLURAL NAME OF THE CREATURE KIND, {count} how many',
             'escort': '{npc} the person to walk, {place} the destination', 'funeral': '{nemesis} the dead, {item} the urn, {place} where to rest it'}
    for fam in FAMILIES:
        out.append(f'| {fam} | {FAMILY_SLOTS[fam].replace(" ", ", ")} | {notes[fam]} |')
    out += ['', '## 4. Cast', '', '| Slug | Name | Faction | Notes |', '|---|---|---|---|']
    for slug in sorted(cast):
        c = cast[slug]
        out.append(f'| {slug} | {c[0]} | {c[1]} | {c[2]} |')
    out += ['', '## 5. Flags', '',
            '"Set by" and "read by" are computed from the sources (scene ids). Flags with no reader are consequences for later systems (Journal,',
            'Choices tab) or reserved for the next writing pass.', '', '| Flag | Meaning | Set by | Read by |', '|---|---|---|---|']
    for f in sorted(set(flags['set']) | set(flags['read'])):
        if re.match(r'^seen_', f) or re.match(r'^boss_.*_slain$', f):
            continue
        out.append(f'| {f} | {doc.get(f, "(undocumented)")} | {scenes_of(by_scene.get(f, ["(engine)"]))} | {scenes_of(reads.get(f, ["(nobody yet)"]))} |')
    out += ['', '## 6. Ripples', '', '| Ripple | Meaning | Used in |', '|---|---|---|']
    named = sorted(r for r in rumours['ripples'] if not r.startswith(('set_', 'clear_')))
    for r in sorted(set(named) | KNOWN_RIPPLES):
        out.append(f'| {r} | {ripdoc.get(r, DEFAULT_RIPPLE.get(r, "(undocumented)"))} | {scenes_of(rumours["ripples"].get(r, ["(engine)"]))} |')
    gen = sorted(r for r in rumours['ripples'] if r.startswith(('set_', 'clear_')))
    out.append(f'| set_<flag>, clear_<flag> | generic: sets or clears the flag when it fires ({len(gen)} distinct uses) | see the flag table |')
    out += ['', '## 7. Rumours', '', '| Rumour | What NPCs say (en) | Used in |', '|---|---|---|']
    ids = set(rumours['used']) | set(rumdoc) | set(tones.get('rumour', {}))
    for r in sorted(ids):
        txt = rumdoc.get(r)
        if not txt and r in tones.get('rumour', {}):
            txt = tones['rumour'][r][0]
        out.append(f'| {r} | {(txt[0] if txt else "(undocumented)")} | {scenes_of(rumours["used"].get(r, ["(not used by a scene)"]))} |')
    out += ['', '## 8. Quest families', '', f'`quest.start:<family>` is used with: {", ".join(sorted({f for f in FAMILIES}))}. Texts: `noctis.quest.<family>.<tone>.<part>.<n>`;',
            'tones `house` (vampires), `pack` (werewolves), `order` (hunters). The engine picks a variant by a stable hash of the quest id.', '']
    REGISTRY.write_text('\n'.join(out), encoding='utf-8', newline='\n')
    print('wrote', REGISTRY.relative_to(ROOT))


DEFAULT_RIPPLE = {
    'nemesis_returns': 'A spared or captured Nemesis comes back in about N days with a favour or a knife, by the memory it kept (SPARED, HUMILIATED).',
    'succession_resolves': 'The backed candidate is promoted to the empty seat (reads the flags backed_*).',
    'witness_talks': 'A Masquerade witness spreads what it saw: Exposure rises in the region and a Dawn Order party may be sent.',
    'young_remember': 'The young of a pack remember how the player decided the moot: esteem with that pack moves by the flag set.'}


# ----------------------------------------------------------------------------------------------------------- main
# ----------------------------------------------------------------------------------------------------------- reach
PENDING = SRC / 'reach_pending.txt'


def residents():
    """Characters a resident of a faction can become (Dialogue.RESIDENTS): the only people the game lets you talk story to."""
    src = (JAVA / 'Dialogue.java').read_text(encoding='utf8')
    block = src[src.index('RESIDENTS = Map.of('):src.index('NAMES = new HashMap')]
    out = set()
    for m in re.finditer(r'new String\[\] \{([^}]*)\}', block):
        out |= {x.strip('" ') for x in m.group(1).split(',')} - {''}
    return out


def unreachable(scripts):
    """Scene ids that no code path opens, mirroring the four openers: Dialogue.nextScene and the teacher button (residents),
    Elders.open (oath_*), NemesisTalk (nem_*), and any scene a Java opener has claimed with a wired:<opener> tag."""
    people = residents()
    out = []
    for s in scripts:
        tags = s['tags']
        tag = lambda p: next((t[len(p):] for t in tags if t.startswith(p)), '')
        kind, trigger, char = tag('kind:'), tag('trigger:'), tag('char:')
        if s['id'].startswith(('oath_', 'nem_')) or any(t.startswith('wired:') for t in tags):
            continue
        if kind == 'teacher':
            ok = char in people
        elif kind == 'boss':
            ok = any(t.startswith('boss:') for t in tags)  # SceneTalk.bossScene opens it when the fight begins, ends or is left
        elif kind == 'nemesis':
            ok = False
        elif kind in ('chain', 'masq') and char not in people and any(t.startswith('faction:') for t in tags):
            ok = True  # delivered by Story.step when the player is in a settlement of that faction
        elif trigger and trigger != 'talk':
            ok = False
        else:
            ok = char in people
        if not ok:
            out.append(s['id'])
    return sorted(out)


def check_reach(scripts, whole):
    dead = unreachable(scripts)
    pending = {l.strip() for l in PENDING.read_text(encoding='utf8').splitlines() if l.strip() and not l.startswith('#')} if PENDING.exists() else set()
    for sid in dead:
        if sid not in pending:
            err(f'scene {sid!r} cannot be opened by any code path (give it a resident character, claim it with a wired:<opener> tag, or open it from Java)')
    if whole:
        for sid in sorted(pending - set(dead)):
            warn(f'scene {sid!r} is listed in reach_pending.txt but is reachable now: remove it from the list')
    return dead


def main():
    args = sys.argv[1:]
    quiet = '--quiet' in args
    one = None
    if '--file' in args:
        one = args[args.index('--file') + 1]
        files = [Path(one)]
    else:
        files = sorted(SRC.glob('scenes_*.py')) + sorted(SRC.glob('tones*.py')) + sorted(SRC.glob('quests_*.py'))
    scripts, tones, quests, meta = load(files)
    errs = L.validate(scripts) + L.check_tones(tones) + L.check_quests(quests)
    for e in errs:
        err(e)
    speakers = set()
    for m in meta:
        speakers |= set(m['CAST'])
    flags = {'set': defaultdict(list), 'read': defaultdict(list), 'unset': defaultdict(list)}
    rumours = {'used': defaultdict(list), 'ripples': defaultdict(list)}
    if one:
        speakers |= set(re.findall(r"'([a-z_]+)'", ' '.join(sorted(p.stem for p in SRC.glob('scenes_*.py')))))
        speakers |= {s['speaker'] for s in scripts}
    defining = check_scripts(scripts, speakers, rumours, flags)
    dead = check_reach(scripts, not one)
    if '--write-pending' in args:
        PENDING.write_text('# Scenes no code path opens yet (tools/dialogue_check.py --reach). Shrink this list as each is wired; never grow it.\n' + '\n'.join(dead) + '\n', encoding='utf8')
    if '--reach' in args:
        print(f'{len(dead)} of {len(scripts)} scenes are unreachable:')
        for sid in dead:
            print('  ', sid)
    check_tone_texts(tones, set(tones.get('rumour', {})))
    check_quest_texts(quests)
    documented = set()
    rumdoc = set()
    ripdoc = set()
    for m in meta:
        documented |= set(m['FLAGS'])
        rumdoc |= set(m['RUMOURS'])
        ripdoc |= set(m['RIPPLES'])
    scene_ids = {s['id'] for s in scripts}
    whole = not one
    check_flags(flags, scene_ids, documented, whole)
    for r, where in sorted(rumours['ripples'].items()):
        if r.startswith(('set_', 'clear_')):
            continue
        if r not in KNOWN_RIPPLES and r not in ripdoc:
            err(f'ripple {r!r} has no handler: it is not a known ripple and not in any RIPPLES dict (used in {where[0]})')
    for r, where in sorted(rumours['used'].items()):
        if r not in rumdoc and r not in tones.get('rumour', {}) and r != 'nemesis_secrets':
            err(f'rumour {r!r} is not in any RUMOURS dict nor a topic of tone rumour (used in {where[0]})')
    if scripts and defining > max(1, len(scripts) // 4):
        warn(f'{defining} defining choices in {len(scripts)} scenes (rule: at most one per 4 scenes)')
    if '--registry' in args:
        write_registry(scripts, meta, flags, rumours, tones)
    if '--stats' in args or one is None or one:
        stats(scripts, tones, quests)
    if not quiet:
        for w in warnings:
            print('warn:', w)
    for e in errors:
        print('ERROR:', e)
    print(f'{len(errors)} errors, {len(warnings)} warnings')
    sys.exit(1 if errors else 0)


if __name__ == '__main__':
    main()
