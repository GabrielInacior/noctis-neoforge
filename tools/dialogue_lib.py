"""Authoring helpers and the validator for dialogue scripts. See docs/DIALOGUE.md.

A script is a small graph. Text is written twice, English and Brazilian Portuguese, side by side:

    S('hunt_offer', 'giver', {
        'start': N(('Corvin has taken eleven of ours.', 'Corvin levou onze dos nossos.'), [
            O(('I will hunt him.', 'Eu vou caçá-lo.'), 'accept', do=['quest.start:hunt'], weight='major'),
            O(('Not today.', 'Hoje não.'), 'end'),
        ]),
        'accept': N((...), end=True),
    })

Conditions (all must hold for an option to be offered; a failed one with `show=True` stays visible and greyed):
    esteem>=N  esteem<=N  rung>=N  rung<=N  level>=N  stage>=N  conscience>=N  conscience<=N
    pact:vampire|werewolf|hunter   line:<bloodline>   art:<art id>   trait:<id>
    flag:<id>  !flag:<id>   quest:<template>=<STATE>   time:day|night   moon:full|new
    item:<id>*N   knowledge:<slot>>=N   nemesis:exists   settlement:wounded
Effects (run in order when the option is taken):
    quest.start:<template>  quest.advance:<template>  quest.fail:<template>  quest.complete:<template>
    esteem:+N | esteem:<faction>:+N   grudge:+N   conscience:+N
    give:<item>*N  take:<item>*N   flag:<id>  unflag:<id>   rumour:<id>   ripple:<N>d:<id>
    teach:<art id>   trade   end
    chronicle   (gives the Chronicle of the player's reign)   realm:<faction>:<faction>:+N|-N   (shifts how two realms regard each other)
    oath:<bloodline>   (only in the Elder scenes of the Hall of Oaths; defining, with a confirm text)
Targets (`go`): a node id of the same script, or `end`.
Slots usable in any text: {npc} {player} {place} {near} {nemesis} {rank} {faction} {item} {count} {days} {reward} {fact}
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'src/main/resources/data/noctis/dialogue'
LANG = ROOT / 'src/main/resources/assets/noctis/lang'

MAX_LINE, MAX_OPTION, MAX_OPTIONS = 420, 90, 4
WEIGHTS = ('minor', 'major', 'defining')
SLOTS = {'npc', 'player', 'place', 'near', 'nemesis', 'rank', 'faction', 'item', 'count', 'days', 'reward', 'fact'}
COND = [re.compile(p) for p in (
    r'^(esteem|rung|level|stage|conscience)(>=|<=)-?\d+$', r'^pact:(vampire|werewolf|hunter)$', r'^line:[a-z_]+$',
    r'^art:[a-z_]+$', r'^trait:[a-z_]+$', r'^!?flag:[a-z0-9_]+$', r'^quest:[a-z_]+=(OFFERED|ACTIVE|READY|COMPLETED|FAILED|EXPIRED|ABANDONED)$',
    r'^time:(day|night)$', r'^moon:(full|new)$', r'^item:[a-z0-9_:]+\*\d+$', r'^knowledge:[a-z_]+>=[0-3]$',
    r'^nemesis:exists$', r'^settlement:wounded$')]
EFF = [re.compile(p) for p in (
    r'^quest\.(start|advance|fail|complete):[a-z_]+$', r'^esteem:([a-z_]+:)?[+-]\d+$', r'^grudge:[+-]\d+$', r'^conscience:[+-]\d+$',
    r'^(give|take):[a-z0-9_:]+\*\d+$', r'^(un)?flag:[a-z0-9_]+$', r'^rumour:[a-z_]+$', r'^ripple:\d+d:[a-z_]+$', r'^teach:[a-z_]+$', r'^oath:[a-z_]+$', r'^trade$', r'^end$',
    r'^bond:[a-z_]+:[1-3]$', r'^tessera:[a-z_]+:(slain|stolen|given)$', r'^fight$', r'^heist$', r'^(heir|steal|rouse|lull|read|vigil)$', r'^verdict:(kill|betray|befriend)$', r'^chronicle$', r'^trial:(lim_vigil|crd_collectors)$', r'^realm:[a-z]+:[a-z]+:[+-]\d+$')]


class T(tuple):
    """(english, portuguese)"""


def N(line, options=(), end=False, speaker=None):
    return dict(line=line, options=list(options), end=end, speaker=speaker)


def O(text, go, if_=(), do=(), weight='minor', show=False, confirm=None, why=None):
    return dict(text=text, go=go, cond=list(if_), do=list(do), weight=weight, show=show, confirm=confirm, why=why)


def S(sid, speaker, nodes, tags=()):
    return dict(id=sid, speaker=speaker, nodes=nodes, tags=list(tags))


def slots(text):
    return set(re.findall(r'\{([a-z]+)\}', text))


def check_text(where, t, errs, maxlen):
    if not (isinstance(t, tuple) and len(t) == 2 and all(isinstance(x, str) and x.strip() for x in t)):
        errs.append(f'{where}: text must be (english, portuguese), both filled')
        return
    en, pt = t
    if len(en) > maxlen or len(pt) > maxlen:
        errs.append(f'{where}: too long ({len(en)}/{len(pt)} > {maxlen})')
    if slots(en) != slots(pt):
        errs.append(f'{where}: slots differ en={sorted(slots(en))} pt={sorted(slots(pt))}')
    bad = (slots(en) | slots(pt)) - SLOTS
    if bad:
        errs.append(f'{where}: unknown slots {sorted(bad)}')
    for x in t:
        if '%' in x or '§' in x:
            errs.append(f'{where}: no % or section codes in dialogue text')
        if '  ' in x or x != x.strip():
            errs.append(f'{where}: stray spaces')


def validate(scripts):
    errs, seen = [], set()
    for s in scripts:
        sid = s['id']
        if sid in seen:
            errs.append(f'{sid}: duplicate script id')
        seen.add(sid)
        nodes = s['nodes']
        if 'start' not in nodes:
            errs.append(f'{sid}: no start node')
            continue
        reach, todo = set(), ['start']
        while todo:
            n = todo.pop()
            if n in reach or n not in nodes:
                continue
            reach.add(n)
            for o in nodes[n]['options']:
                if o['go'] != 'end':
                    todo.append(o['go'])
        for nid, n in nodes.items():
            w = f'{sid}.{nid}'
            if nid not in reach:
                errs.append(f'{w}: unreachable')
            check_text(w, n['line'], errs, MAX_LINE)
            opts = n['options']
            if not opts and not n['end']:
                errs.append(f'{w}: dead end (no options and not marked end=True)')
            if opts and n['end']:
                errs.append(f'{w}: marked end but has options')
            if len(opts) > MAX_OPTIONS:
                errs.append(f'{w}: {len(opts)} options (max {MAX_OPTIONS})')
            if opts and not any(not o['cond'] for o in opts):
                errs.append(f'{w}: no option that is always available (the player could be stuck)')
            for i, o in enumerate(opts, 1):
                ow = f'{w}.o{i}'
                check_text(ow, o['text'], errs, MAX_OPTION)
                if o['go'] != 'end' and o['go'] not in nodes:
                    errs.append(f'{ow}: goes to missing node {o["go"]!r}')
                if o['weight'] not in WEIGHTS:
                    errs.append(f'{ow}: weight {o["weight"]!r}')
                if o['weight'] == 'defining' and not o['confirm']:
                    errs.append(f'{ow}: a defining choice needs a confirm text')
                if o['confirm']:
                    check_text(ow + '.confirm', o['confirm'], errs, MAX_LINE)
                if o['show'] and o['cond'] and not o['why']:
                    errs.append(f'{ow}: a visible locked option needs a why text')
                if o['why']:
                    check_text(ow + '.why', o['why'], errs, MAX_OPTION)
                for c in o['cond']:
                    if not any(p.match(c) for p in COND):
                        errs.append(f'{ow}: bad condition {c!r}')
                for e in o['do']:
                    if not any(p.match(e) for p in EFF):
                        errs.append(f'{ow}: bad effect {e!r}')
    return errs


def compile_script(s):
    """-> (json dict with keys instead of text, {key: (en, pt)})"""
    keys = {}
    nodes = {}
    for nid, n in s['nodes'].items():
        k = f'noctis.dlg.{s["id"]}.{nid}'
        keys[k] = n['line']
        opts = []
        for i, o in enumerate(n['options'], 1):
            ok = f'{k}.o{i}'
            keys[ok] = o['text']
            od = {'text': ok, 'go': o['go']}
            if o['cond']:
                od['if'] = o['cond']
            if o['do']:
                od['do'] = o['do']
            if o['weight'] != 'minor':
                od['weight'] = o['weight']
            if o['show']:
                od['show'] = True
                keys[ok + '.why'] = o['why']
                od['why'] = ok + '.why'
            if o['confirm']:
                keys[ok + '.confirm'] = o['confirm']
                od['confirm'] = ok + '.confirm'
            opts.append(od)
        nd = {'line': k}
        if opts:
            nd['options'] = opts
        if n['end']:
            nd['end'] = True
        if n.get('speaker'):
            nd['speaker'] = n['speaker']
        nodes[nid] = nd
    return {'id': s['id'], 'speaker': s['speaker'], 'tags': s['tags'], 'nodes': nodes}, keys


def compile_tones(tones):
    """tones = {tone: {topic: [(en, pt), ...]}} -> (json, keys). Each variant is one rule-built line."""
    out, keys = {}, {}
    for tone, topics in tones.items():
        out[tone] = {}
        for topic, variants in topics.items():
            out[tone][topic] = []
            for i, t in enumerate(variants):
                k = f'noctis.dlg.tone.{tone}.{topic}.{i + 1}'
                keys[k] = t
                out[tone][topic].append(k)
    return out, keys


def check_tones(tones):
    errs = []
    for tone, topics in tones.items():
        for topic, variants in topics.items():
            if len(variants) < 4:
                errs.append(f'tone {tone}.{topic}: fewer than 4 variants')
            seen = set()
            for i, t in enumerate(variants):
                check_text(f'tone {tone}.{topic}.{i + 1}', t, errs, 200)
                if isinstance(t, tuple) and t[0] in seen:
                    errs.append(f'tone {tone}.{topic}.{i + 1}: duplicate line')
                seen.add(t[0] if isinstance(t, tuple) else None)
    return errs


# ---------------------------------------------------------------------------------------------------------------
# Quest text banks: the words of every generated quest, per family and tone. The engine picks a variant by a stable
# hash of the quest id, so a quest always reads the same and two neighbouring quests read differently.

QUEST_PARTS = ('title', 'premise', 'accept', 'progress', 'ready', 'done', 'fail', 'abandon')
QUEST_MIN = {'title': 6, 'premise': 6, 'accept': 4, 'progress': 4, 'ready': 4, 'done': 6, 'fail': 4, 'abandon': 3}
QUEST_MAX = {'title': 60, 'premise': 380, 'accept': 220, 'progress': 160, 'ready': 200, 'done': 300, 'fail': 260, 'abandon': 220}


def check_quests(quests):
    """quests = {family: {tone: {part: [T, ...]}}} where part is one of QUEST_PARTS"""
    errs = []
    for fam, tones in quests.items():
        for tone, parts in tones.items():
            for part in QUEST_PARTS:
                lst = parts.get(part, [])
                if len(lst) < QUEST_MIN[part]:
                    errs.append(f'quest {fam}.{tone}.{part}: {len(lst)} variants (min {QUEST_MIN[part]})')
                seen = set()
                for i, t in enumerate(lst):
                    check_text(f'quest {fam}.{tone}.{part}.{i + 1}', t, errs, QUEST_MAX[part])
                    if isinstance(t, tuple) and t[0] in seen:
                        errs.append(f'quest {fam}.{tone}.{part}.{i + 1}: duplicate text')
                    seen.add(t[0] if isinstance(t, tuple) else None)
            extra = set(parts) - set(QUEST_PARTS)
            if extra:
                errs.append(f'quest {fam}.{tone}: unknown parts {sorted(extra)}')
    return errs


def compile_quests(quests):
    out, keys = {}, {}
    for fam, tones in quests.items():
        out[fam] = {}
        for tone, parts in tones.items():
            out[fam][tone] = {}
            for part in QUEST_PARTS:
                out[fam][tone][part] = []
                for i, t in enumerate(parts.get(part, [])):
                    k = f'noctis.quest.{fam}.{tone}.{part}.{i + 1}'
                    keys[k] = t
                    out[fam][tone][part].append(k)
    return out, keys
