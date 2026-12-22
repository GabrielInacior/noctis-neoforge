"""Checks the story as a whole (docs/LORE.md, 'Story depth round'). Run by tools/check.py.

  python tools/story_check.py            errors and a summary
  python tools/story_check.py --audit    the campaign map: scenes by act and thread, flags set and read, what is still not reached

What it proves, from the sources only (no game needed; the walks through the acts are in the GameTest StoryTest):
  * every flag the story data (threads, Chronicle) or a story scene reads is set by some scene or by the engine
  * every flag a story scene sets is read somewhere (a scene condition, a needs: tag, a thread step, a Chronicle line)
  * every story scene, every chain and town scene is reachable: a fixpoint over the needs: tags says which flags can ever be set
  * every thread step can be done, every thread can be finished, every one of the five endings can be reached
  * every character who speaks has a name (a resident of the Dialogue table, or story_data.NAMES), and every where: tag names a place
  * English and Portuguese match: same placeholders, both filled, both keys in the language files
  * the Chronicle and the thread chapters fit in the bounded sizes of the Journal packet and the written book"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / 'dialogue_src'))
import dialogue_check as DC  # noqa: E402
import story_data as D  # noqa: E402
import echo_data as E  # noqa: E402

JAVA = ROOT / 'src/main/java/br/noctis'
LANG = ROOT / 'src/main/resources/assets/noctis/lang'
SRC = HERE / 'dialogue_src'
errors, notes = [], []
MAX_PAGES, MAX_CHAPTERS, JOURNAL_CAP = 90, 16, 48

ENGINE = re.compile(r'^(seen_[a-z0-9_]+|boss_[a-z_]+_slain|compact_[a-z]+_(bond[1-3]|done)|story_[a-z0-9_]+|vault_(reign|release|mend)|due:[a-z0-9_]+|promised:[a-z_]+|compact_[a-z]+_done|won_[a-z_]+)$')
ENDINGS = {'w_end_tyrant': ('vault_reign', 'story_epithet_tyrant'), 'w_end_hidden': ('vault_reign', 'story_epithet_hidden'), 'w_end_concord': ('vault_reign', 'story_epithet_concord'),
           'w_end_release': ('vault_release',), 'w_end_mend': ('vault_mend',)}


def err(m):
    errors.append(m)


def java_text():
    return '\n'.join(p.read_text(encoding='utf-8') for p in sorted(JAVA.glob('*.java')))


def java_names():
    text = (JAVA / 'Dialogue.java').read_text(encoding='utf-8')
    names = set(re.findall(r'name\("([a-z_]+)", T\.n\(', text))
    rows = re.findall(r'"(?:vesper|frostfang|dawn|thorns|pale|cinder|ashen|penitent|bjorn)", new String\[\] \{([^}]*)\}', text)
    residents = set()
    for r in rows:
        residents |= {x.strip('" ') for x in r.split(',')} - {''}
    return names, residents


def sites():
    return set(re.findall(r'site\("([a-z_]+)", "[a-z]+", \d, T\.n', (JAVA / 'WorldBrain.java').read_text(encoding='utf-8')))


def factions():
    return set(re.findall(r'new Faction\("([a-z]+)"', (JAVA / 'Denizens.java').read_text(encoding='utf-8')))


def cond_flags(cond):
    """Flags a (possibly | joined) condition reads, as (flag, negated)."""
    out = []
    for alt in cond.split('|'):
        neg = alt.startswith('!')
        alt = alt.lstrip('!')
        if alt.startswith('flag:'):
            out.append((alt[5:], neg))
    return out


def load_all():
    files = sorted(SRC.glob('scenes_*.py'))
    scripts, _, _, meta = DC.load(files)
    return scripts, meta


def tag(s, p):
    return next((t[len(p):] for t in s['tags'] if t.startswith(p)), '')


def option_conds(s):
    for n in s['nodes'].values():
        for o in n['options']:
            yield from o['cond']


def option_sets(s):
    for n in s['nodes'].values():
        for o in n['options']:
            for e in o['do']:
                if e.startswith('flag:'):
                    yield e[5:]
                elif e.startswith('ripple:') and e.split(':')[2].startswith('set_'):
                    yield e.split(':')[2][4:]  # the generic ripple set_<flag>, a few days later


def main():
    audit = '--audit' in sys.argv
    scripts, meta = load_all()
    byid = {s['id']: s for s in scripts}
    names, residents = java_names()
    jtext = java_text()
    story_ids = {s['id'] for s in scripts if any(t == 'wired:story' for t in s['tags'])}
    chain_ids = {s['id'] for s in scripts if tag(s, 'kind:') in ('chain', 'masq') and tag(s, 'char:') not in residents and tag(s, 'faction:')}
    delivered = story_ids | chain_ids
    known_sites, known_f = sites(), factions()

    # ------------------------------------------------------------------ who sets, who reads
    sets = defaultdict(set)
    reads = defaultdict(set)
    for s in scripts:
        for f in option_sets(s):
            sets[f].add(s['id'])
        for c in option_conds(s):
            for f, _ in cond_flags(c):
                reads[f].add(s['id'])
        for t in s['tags']:
            if t.startswith('needs:'):
                for f, _ in cond_flags(t[6:]):
                    reads[f].add(s['id'])
    thread_reads = set()
    for t in D.THREADS:
        for c in t['start']:
            thread_reads |= {f for f, _ in cond_flags(c)}
        for st in t['steps']:
            for c in st['done']:
                thread_reads |= {f for f, _ in cond_flags(c)}
    chron_reads = set()
    for _, _, when, _, _ in D.CHRON:
        chron_reads |= {f for f, _ in cond_flags(when)}
    for f in thread_reads | chron_reads:
        reads[f].add('(story_data)')

    def engine(f):
        return bool(ENGINE.match(f)) or ('"' + f + '"') in jtext

    for f, who in sorted(reads.items()):
        if f not in sets and not engine(f) and not f.startswith('seen_'):
            err(f'flag {f!r} is read ({", ".join(sorted(who)[:3])}) but no scene sets it and no engine code names it')
    story_files = {m['file'] for m in meta if m['file'].startswith('scenes_story_')}
    mine = set()
    for m in meta:
        if m['file'] in story_files:
            mine |= set(m['FLAGS'])
    for f in sorted(mine):
        if f not in sets:
            err(f'flag {f!r} is documented in a story file but no scene sets it')
        elif f not in reads and not f.startswith('story_'):
            err(f'flag {f!r} is set by a story scene but nothing reads it (a choice without a consequence)')

    # ------------------------------------------------------------------ no choice without a consequence, anywhere
    for f in sorted(sets):
        if f not in reads and f not in E.ECHOES and not engine(f) and not f.startswith('seen_'):
            err(f'flag {f!r} is set ({", ".join(sorted(sets[f])[:3])}) but never read: read it, give it an echo (tools/echo_data.py) or drop it')
    for f, (owner, valence, en, pt) in E.ECHOES.items():
        if f not in sets:
            err(f'echo for {f!r}: no scene sets that flag')
        if owner not in known_f and owner not in ('house', 'pack', 'order'):
            err(f'echo for {f!r}: unknown owner {owner!r}')
        if valence not in (-1, 0, 1) or not en or not pt or len(en) > 120 or len(pt) > 130:
            err(f'echo for {f!r}: bad valence or text')
    # ------------------------------------------------------------------ no scene that nothing can open (and no "pending" excuses)
    lost = DC.unreachable(scripts)
    if lost:
        err(f'{len(lost)} scenes that no code path opens: {", ".join(lost[:8])}')
    for t in D.THREADS:
        for st in t['steps']:
            w = D.WHERE.get(t['id'], {}).get(st['id'])
            if not w:
                err(f'thread {t["id"]}.{st["id"]}: no place in story_data.WHERE (the guide cannot point at it)')
                continue
            w = w.split('@')[0]
            if w.startswith('site:') and w[5:] not in known_sites or w.startswith('faction:') and w[8:] not in known_f or not re.match(r'^(hall|any|realm:(limiar|gehena)|site:[a-z_]+|faction:[a-z]+)$', w):
                err(f'thread {t["id"]}.{st["id"]}: bad place {w!r}')

    # ------------------------------------------------------------------ the fixpoint: which scenes can ever open
    possible = set()
    open_ = set()
    changed = True

    def has(f):
        return f in possible or engine(f) and not f.startswith('seen_') and not f.startswith('boss_')

    while changed:
        changed = False
        for s in scripts:
            if s['id'] in open_:
                continue
            ok = True
            for t in s['tags']:
                if not t.startswith('needs:'):
                    continue
                c = t[6:]
                for alt in c.split('|'):
                    pass
                good = False
                for alt in c.split('|'):
                    if alt.startswith('!'):
                        good = True
                    elif alt.startswith('flag:seen_'):
                        good |= alt[10:] in open_
                    elif alt.startswith('flag:'):
                        good |= has(alt[5:])
                    else:
                        good = True
                if not good:
                    ok = False
                    break
            if ok:
                open_.add(s['id'])
                possible |= {f for f in option_sets(s)}
                changed = True
    dead = sorted(delivered - open_)
    for d in dead:
        err(f'scene {d!r} is delivered by the story driver but its needs: can never all hold')
    for end, flags in ENDINGS.items():
        if end not in byid:
            err(f'ending scene {end!r} is missing')
        elif end not in open_:
            err(f'ending scene {end!r} cannot be reached')
    for end, flags in ENDINGS.items():
        for f in flags:
            if not (f in possible or engine(f)):
                err(f'ending {end}: flag {f!r} is never set')

    # ------------------------------------------------------------------ threads
    thread_ids = set()
    for t in D.THREADS:
        if t['id'] in thread_ids:
            err(f'thread {t["id"]!r} twice')
        thread_ids.add(t['id'])
        if not t['steps']:
            err(f'thread {t["id"]!r} has no steps')
        for st in t['steps']:
            for c in st['done']:
                group = [f for f, neg in cond_flags(c) if not neg]
                if not group:
                    continue
                if not any(f in possible or (engine(f) and not f.startswith('seen_')) or (f.startswith('seen_') and f[5:] in open_) for f in group):
                    err(f'thread {t["id"]}.{st["id"]}: none of {group} can ever hold')
        for c in t['start']:
            group = [f for f, neg in cond_flags(c) if not neg]
            if group and not any(f in possible or (engine(f) and not f.startswith('seen_')) or (f.startswith('seen_') and f[5:] in open_) for f in group):
                err(f'thread {t["id"]} cannot start: none of {group} can ever hold')
    for s in scripts:
        th = tag(s, 'thread:')
        if th and th not in thread_ids:
            err(f'scene {s["id"]!r} is in thread {th!r}, which story_data does not define')
    for th in sorted(thread_ids):
        if th not in {tag(s, 'thread:') for s in scripts} and th not in ('house_vampire', 'house_wolf', 'house_hunter', 'town', 'first_light'):
            notes.append(f'thread {th!r} has no tagged scene (it follows scenes of other files)')

    # ------------------------------------------------------------------ names, places, effects
    speakers = set()
    for s in scripts:
        if s['id'] in delivered:
            for who in {s['speaker']} | {n['speaker'] for n in s['nodes'].values() if n['speaker']} | {tag(s, 'char:')}:
                if who and who not in ('narrator', 'npc', 'giver'):
                    speakers.add(who)
    for who in sorted(speakers):
        if who not in names and who not in D.NAMES:
            err(f'speaker {who!r} of a delivered scene has no name (Dialogue.NAMES or story_data.NAMES)')
    for s in scripts:
        if s['id'] not in delivered:
            continue
        w = tag(s, 'where:') or 'town'
        if not re.match(r'^(hall|town|site:[a-z_]+|realm:(limiar|gehena|overworld))$', w):
            err(f'scene {s["id"]!r}: bad where: {w!r}')
        if w.startswith('site:') and w[5:] not in known_sites:
            err(f'scene {s["id"]!r}: unknown site {w[5:]!r}')
        fa = tag(s, 'faction:')
        if fa and fa not in known_f:
            err(f'scene {s["id"]!r}: unknown faction {fa!r}')
        for n in s['nodes'].values():
            for o in n['options']:
                for e in o['do']:
                    m = re.match(r'^realm:([a-z]+):([a-z]+):[+-]\d+$', e)
                    if m and (m.group(1) not in known_f or m.group(2) not in known_f or m.group(1) == m.group(2)):
                        err(f'scene {s["id"]!r}: bad realm effect {e!r}')

    # ------------------------------------------------------------------ text parity and language files
    en = json.loads((LANG / 'en_us.json').read_text(encoding='utf-8'))
    pt = json.loads((LANG / 'pt_br.json').read_text(encoding='utf-8'))
    import story_build as B
    _, keys = B.compile_story()
    for k, (a, b) in keys.items():
        if not a.strip() or not b.strip():
            err(f'{k}: empty text')
        if a.count('%s') != b.count('%s'):
            err(f'{k}: %s count differs between en and pt')
        if k not in en or k not in pt:
            err(f'{k}: missing from the language files (run tools/story_build.py)')
        elif en[k] != a or pt[k] != b:
            err(f'{k}: language file is stale (run tools/story_build.py)')
    # ------------------------------------------------------------------ bounded sizes
    per_section = defaultdict(int)
    for sec, *_ in D.CHRON:
        per_section[sec] += 1
    worst = 1 + 1 + 3 + 2 + sum(-(-n // 2) for n in per_section.values()) + 3
    if worst > MAX_PAGES:
        err(f'the Chronicle could need {worst} pages (cap {MAX_PAGES})')
    pages = [len(en[f'noctis.story.chron.{c}']) for _, c, *_ in D.CHRON if f'noctis.story.chron.{c}' in en]
    if pages and max(pages) > 200:
        err('a Chronicle sentence is longer than 200 characters')
    if len(D.THREADS) + 5 > JOURNAL_CAP:
        err('more thread chapters than the Journal packet reads')
    for t in D.THREADS:
        if len(t['steps']) + 1 > 32:
            err(f'thread {t["id"]}: more than 31 steps')
    ids = [c for _, c, *_ in D.CHRON]
    if len(ids) != len(set(ids)):
        err('duplicate Chronicle id')

    # ------------------------------------------------------------------ summary
    new = [s for s in scripts if s['id'] in story_ids]
    nodes = sum(len(s['nodes']) for s in new)
    print(f'story: {len(D.THREADS)} threads ({sum(len(t["steps"]) for t in D.THREADS)} steps), {len(new)} story scenes + {len(chain_ids)} delivered chain/town scenes, '
          f'{len(D.CHRON)} Chronicle lines, {len(ENDINGS)} endings, {len(D.NAMES)} story names, {len(delivered & open_)} / {len(delivered)} delivered scenes reachable')
    if audit:
        for n in notes:
            print('note:', n)
        print('flags set by story scenes:', len(mine), '| read:', len({f for f in mine if f in reads}))
        for t in D.THREADS:
            print(f'  act {t["act"]} {t["id"]:<14} {len(t["steps"])} steps')
        print('nodes of story scenes:', nodes)
    if errors:
        print('\n'.join('ERROR: ' + e for e in errors))
        print(len(errors), 'errors')
        sys.exit(1)


if __name__ == '__main__':
    main()
