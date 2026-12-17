"""Validate the in-game Guide (assets/noctis/guide) without running Minecraft. Standard library only.

Checks: every page of the index exists and every JSON file is listed; every [[link]], see-also, link block and index
block points at a page or category; every image exists (or is a known pending picture); every lang key the page needs
exists in en_us and pt_br; recipes, items, entities, fiends, rites, bloodlines and milestones named by blocks exist.
Run: python tools/guide_check.py [--strict]. --strict also fails on pictures that are still pending.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / 'src/main/resources'
A = RES / 'assets/noctis'
G = A / 'guide'
JAVA = ROOT / 'src/main/java/br/noctis'
LINK = re.compile(r'\[\[([^\]|]*)(?:\|[^\]]*)?\]\]')
MIN_PAGES = 120


def load(p):
    return json.loads(p.read_text(encoding='utf-8'))


PT_LITERAL = re.compile(r'[ãõçáéíóúâêôà]|\b(Casa|Ninhada|Hoste|Devastadores|Fortaleza|Ordem|Matilha|Corte|Dinastia|Sangue|Caçador)\b')
EN_LITERAL = re.compile(r'\b(and|or|to|the|of|with|default|grudge|below|days|until|from)\b', re.I)


def language_leaks():
    """Literal strings that only make sense in one language. Write them as `english \u00a6 portugues` in tools/guide_src."""
    out = []
    def walk(o, page):
        if isinstance(o, dict):
            for v in o.values():
                walk(v, page)
        elif isinstance(o, list):
            for v in o:
                walk(v, page)
        elif isinstance(o, str) and o.startswith('='):
            visible = re.sub(r'`[^`]*`', ' ', re.sub(r'\[\[[^|\]]*\|', ' ', o[1:]))
            if PT_LITERAL.search(visible):
                out.append('%s: Portuguese text shown in every language: %s' % (page, o[1:]))
            elif EN_LITERAL.search(visible) and '[[' not in o:
                out.append('%s: English text shown in every language: %s' % (page, o[1:]))
    base = Path(__file__).resolve().parents[1] / 'src/main/resources/assets/noctis/guide/pages'
    for f in sorted(base.glob('*.json')):
        walk(json.loads(f.read_text(encoding='utf-8')), f.stem)
    return out


def main():
    strict = '--strict' in sys.argv
    errors, warns = [], []
    index = load(G / 'index.json')
    en, pt = load(A / 'lang/en_us.json'), load(A / 'lang/pt_br.json')
    items = {p.stem for p in (A / 'items').glob('*.json')}
    recipes = load(G / 'recipes.json')
    fiends = set(re.findall(r'new Kind\("([a-z_]+)"', (JAVA / 'Fiends.java').read_text(encoding='utf-8')))
    rites = set(re.findall(r'new Rite\("([a-z_0-9]+)"', (JAVA / 'Rites.java').read_text(encoding='utf-8')))
    if not rites:
        rites = set(re.findall(r'"((?:renewal|recall|inscription|vigor|shroud|binding|red_moon|trial_\w+|elder_\d|cinders|void|ascension))"',
                               (JAVA / 'Rites.java').read_text(encoding='utf-8')))
    lines = set(re.findall(r'new Line\("(\w+)"', (JAVA / 'Bloodline.java').read_text(encoding='utf-8')))
    boss_count = 10
    cats = {c['id']: c for c in index['categories']}
    ids = {}
    for c in index['categories']:
        for p in c['pages']:
            if p['id'] in ids:
                errors.append('duplicate page id %s' % p['id'])
            ids[p['id']] = p
            if not re.fullmatch(r'[a-z0-9_]+', p['id']):
                errors.append('bad page id %s' % p['id'])
            if not (G / 'pages' / (p['id'] + '.json')).is_file():
                errors.append('page file missing: %s' % p['id'])
    for f in (G / 'pages').glob('*.json'):
        if f.stem not in ids:
            errors.append('page file not in the index: %s' % f.stem)
    if len(ids) < MIN_PAGES:
        errors.append('only %d pages, the Guide promises at least %d' % (len(ids), MIN_PAGES))
    for k, v in index['start'].items():
        if v not in ids:
            errors.append('start page %s (%s) does not exist' % (v, k))
    ms = index['milestones']
    pending = {}

    def key_ok(key, where):
        for name, lang in (('en_us', en), ('pt_br', pt)):
            if key not in lang:
                errors.append('%s: missing %s key %s' % (where, name, key))

    def link_ok(target, where):
        if target not in ids and target not in cats:
            errors.append('%s: link to unknown page %s' % (where, target))

    def text_field(pid, i, sub, value, where):
        """A text from the JSON: a literal (=) needs nothing, others need keys in both languages."""
        if not isinstance(value, str):
            errors.append('%s: text is not a string' % where)
            return
        if value.startswith('='):
            body = value[1:]
        else:
            key_ok('noctis.guide.%s.%d%s' % (pid, i, ('.' + sub) if sub else ''), where)
            body = en.get('noctis.guide.%s.%d%s' % (pid, i, ('.' + sub) if sub else ''), value)
            pt_body = pt.get('noctis.guide.%s.%d%s' % (pid, i, ('.' + sub) if sub else ''), '')
            for t in LINK.findall(pt_body):
                link_ok(t, where + ' (pt)')
            if pt_body and sorted(LINK.findall(body)) != sorted(LINK.findall(pt_body)):
                errors.append('%s: links differ between en and pt' % where)
        for t in LINK.findall(body):
            link_ok(t, where)

    for pid, entry in ids.items():
        key_ok('noctis.guide.%s.title' % pid, pid)
        if 'summary' in entry:
            key_ok('noctis.guide.%s.summary' % pid, pid) if entry['summary'] and not entry['summary'].startswith('=') else None
        if not entry.get('title'):
            errors.append('%s: no English title' % pid)
        for s in entry.get('see', []):
            link_ok(s, pid + ' see')
        if 'unlock' in entry and not (isinstance(entry['unlock'], int) and 1 <= entry['unlock'] <= 100):
            errors.append('%s: bad unlock level' % pid)
        page = load(G / 'pages' / (pid + '.json'))
        for i, b in enumerate(page['blocks']):
            where = '%s block %d (%s)' % (pid, i, b['t'])
            t = b['t']
            if 'text' in b:
                text_field(pid, i, '', b['text'], where)
            if 'cap' in b:
                text_field(pid, i, 'cap', b['cap'], where)
            if t == 'ul':
                for j, v in enumerate(b['items']):
                    text_field(pid, i, str(j), v, where)
            if t in ('kv', 'table'):
                if t == 'table':
                    for c, v in enumerate(b['head']):
                        text_field(pid, i, 'h%d' % c, v, where)
                for r, row in enumerate(b['rows']):
                    for c, v in enumerate(row):
                        text_field(pid, i, '%d.%d' % (r, c), v, where)
            if t == 'img':
                src = b['src']
                if not (A / 'textures/gui' / (src + '.png')).is_file():
                    pending.setdefault(src, []).append(pid)
                if not b.get('w') or not b.get('h'):
                    errors.append('%s: image without size' % where)
            elif t == 'recipe':
                if 'result' in b and b['result'] not in recipes and ':' not in b['result']:
                    errors.append('%s: no recipe for %s' % (where, b['result']))
                if 'id' in b and not (RES / 'data/noctis/recipe' / (b['id'] + '.json')).is_file():
                    errors.append('%s: recipe file %s missing' % (where, b['id']))
            elif t == 'item':
                if ':' not in b['id'] and b['id'] not in items:
                    errors.append('%s: unknown item %s' % (where, b['id']))
            elif t == 'items':
                for x in b['ids']:
                    if ':' not in x and x not in items:
                        errors.append('%s: unknown item %s' % (where, x))
            elif t == 'entity':
                x = b.get('id', '')
                if x and ':' not in x and x not in fiends:
                    errors.append('%s: unknown entity %s' % (where, x))
                if not x and not (0 <= b.get('boss', -1) < boss_count):
                    errors.append('%s: entity without id or boss' % where)
            elif t == 'fiend':
                if b['id'].replace('noctis:', '') not in fiends:
                    errors.append('%s: unknown fiend %s' % (where, b['id']))
            elif t == 'boss':
                if not 0 <= b['boss'] < boss_count:
                    errors.append('%s: boss index out of range' % where)
            elif t == 'rites':
                for f in b['filter'].split(','):
                    if not any(r.startswith(f.strip()) for r in rites):
                        errors.append('%s: no rite starts with %s' % (where, f))
            elif t == 'alchemy':
                if b['station'] not in ('HEMOMANCY', 'CAULDRON', 'BENCH'):
                    errors.append('%s: unknown station' % where)
            elif t == 'bloodline':
                if b['line'] not in lines:
                    errors.append('%s: unknown bloodline %s' % (where, b['line']))
            elif t == 'arts':
                if b['line'] != 'common' and b['line'] not in lines:
                    errors.append('%s: unknown bloodline %s' % (where, b['line']))
                if b['pact'] not in (1, 2, 3):
                    errors.append('%s: bad pact' % where)
            elif t == 'web':
                if b['what'] not in ('spokes', 'talents', 'powers'):
                    errors.append('%s: bad web kind' % where)
            elif t == 'check':
                for s in b['steps']:
                    if s['id'] not in ms:
                        errors.append('%s: unknown milestone %s' % (where, s['id']))
            elif t == 'link':
                link_ok(b['page'], where)
            elif t == 'index':
                if b['cat'] not in cats:
                    errors.append('%s: unknown category %s' % (where, b['cat']))
            elif t not in ('h', 'h3', 'p', 'ul', 'kv', 'table', 'callout', 'sep'):
                errors.append('%s: unknown block type' % where)
    for cid in cats:
        key_ok('noctis.guide.cat.%s.title' % cid, 'category ' + cid)
        key_ok('noctis.guide.cat.%s.summary' % cid, 'category ' + cid)
        if not cats[cid]['pages']:
            errors.append('category %s has no pages' % cid)
    for mid in ms:
        key_ok('noctis.guide.ms.%s' % mid, 'milestone ' + mid)
        key_ok('noctis.guide.ms.%s.hint' % mid, 'milestone ' + mid)
    java_ms = re.search(r'MILESTONES\s*=\s*\{([^}]*)\}', (JAVA / 'Guide.java').read_text(encoding='utf-8'), re.S)
    if java_ms:
        listed = re.findall(r'"(\w+)"', java_ms.group(1))
        if listed != list(ms):
            errors.append('milestones differ from Guide.MILESTONES: %s vs %s' % (list(ms), listed))
    # every guide texture the pages name must stay small
    gdir = A / 'textures/gui/guide'
    total = 0
    for f in gdir.glob('*.png'):
        total += f.stat().st_size
        if f.stat().st_size > 1_000_000:
            errors.append('%s is larger than 1 MB' % f.name)
    if total > 25_000_000:
        errors.append('guide textures total %.1f MB, over 25 MB' % (total / 1e6))
    for src, pages_ in sorted(pending.items()):
        (errors if strict else warns).append('picture pending: %s (%s)' % (src, ', '.join(sorted(set(pages_)))))
    for w in warns:
        print('warn:', w)
    errors += language_leaks()
    if errors:
        print('\n'.join(errors[:120]))
        print('%d error(s)' % len(errors))
        sys.exit(1)
    print('guide check OK: %d pages in %d categories, %d milestones, %d pending pictures, %.1f MB of pictures'
          % (len(ids), len(cats), len(ms), len(pending), total / 1e6))


if __name__ == '__main__':
    main()
