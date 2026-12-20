"""Builds the in-game Guide from its sources. See docs/GUIDE.md.

  python tools/guide_build.py            write the JSON pages, the recipe index, the lang keys and docs/GUIDE_SHOTS.md
  python tools/guide_build.py --check    do everything in memory and fail when a file on disk would change

Inputs : tools/guide_src/*.txt (hand-written pages, English and Brazilian Portuguese side by side),
         tools/guide_src/gen_text.py (texts of the generated pages), the Java sources (bestiary, bloodlines),
         src/main/resources/data/noctis/recipe (recipe index), the picture folder of the Guide.
Outputs: src/main/resources/assets/noctis/guide/{index.json,recipes.json,pages/*.json}
         noctis.guide.* keys in en_us.json and pt_br.json (titles of generated pages in every language)
         docs/GUIDE_SHOTS.md (pictures the pages ask for that do not exist yet)
Run tools/guide_check.py afterwards (tools/check.py does)."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / 'guide_src'))
import guide_lib as L  # noqa: E402

ROOT = L.ROOT
SRC = ROOT / 'tools' / 'guide_src'
RES = ROOT / 'src/main/resources'
OUT = RES / 'assets/noctis/guide'
LANG = RES / 'assets/noctis/lang'
TEX = RES / 'assets/noctis/textures/gui'
JAVA = ROOT / 'src/main/java/br/noctis'
OTHER = ['es_es', 'fr_fr', 'de_de', 'it_it', 'ru_ru', 'zh_cn', 'ja_jp']

import gen_text as G  # noqa: E402

# id, icon, title, summary
CATS = [
    ('start', 'grimorio', G.CAT['start']),
    ('pacts', 'calice', G.CAT['pacts']),
    ('bloodlines', 'oath_vesper', G.CAT['bloodlines']),
    ('lore', 'tessera_vesper', G.CAT['lore']),
    ('progress', 'pilgrim_key', G.CAT['progress']),
    ('web', 'codex_vesper', G.CAT['web']),
    ('arts', 'oath_lilin', G.CAT['arts']),
    ('rites', 'ichor', G.CAT['rites']),
    ('gear', 'initiate_vesper_chestplate', G.CAT['gear']),
    ('ores', 'bloodstone', G.CAT['ores']),
    ('world', 'espelho', G.CAT['world']),
    ('structures', 'vesper_heart', G.CAT['structures']),
    ('factions', 'dawn_sigil', G.CAT['factions']),
    ('bosses', 'elder_heart', G.CAT['bosses']),
    ('bestiary_ow', 'blood_vial', G.CAT['bestiary_ow']),
    ('bestiary_limiar', 'spirit_pearl', G.CAT['bestiary_limiar']),
    ('bestiary_gehena', 'gehenite_ingot', G.CAT['bestiary_gehena']),
    ('building', 'chandelier', G.CAT['building']),
    ('farming', 'bloodrose_petal', G.CAT['farming']),
    ('reference', 'codex_frost', G.CAT['reference']),
]


def load_json(p):
    return json.loads(p.read_text(encoding='utf-8'))


def dump_lang(d):
    return json.dumps(d, ensure_ascii=False, indent=2, sort_keys=True) + '\n'


# ------------------------------------------------------------------ data read from the Java sources

def read_fiends():
    t = (JAVA / 'Fiends.java').read_text(encoding='utf-8')
    rx = re.compile(r'new Kind\("(\w+)", "([^"]+)", "\w+", \d+, \d+, [\d.]+, [\d.]+, (?:true|false), 0x\w+, Trick\.(\w+), "([^"]*)"\)')
    out = []
    for m in rx.finditer(t):
        id, name, trick, biomes = m.groups()
        realm = 'ow' if biomes.startswith('overworld:') else 'limiar' if biomes.startswith('limiar:') else 'gehena'
        out.append((id, name, realm, biomes))
    return out


def read_lines():
    t = (JAVA / 'Bloodline.java').read_text(encoding='utf-8')
    ids = re.findall(r'new Line\("(\w+)", "([^"]+)"', t)
    pact = [int(x) for x in re.search(r'PACT_OF = \{([^}]*)\}', t).group(1).split(',')]
    return [(i, n, pact[k]) for k, (i, n) in enumerate(ids)]


# ------------------------------------------------------------------ generated pages

def gen_pages(langs):
    pages = []
    fiends = read_fiends()
    lines = read_lines()
    en = langs['en_us']

    def name_key(kind, id):
        return ('entity.noctis.' + id) if kind == 'e' else ('noctis.bl.%s.name' % id)

    # bloodlines
    pact_page = {1: 'pact_vampire', 2: 'pact_werewolf', 3: 'pact_hunter'}
    for id, name, pact in lines:
        p = L.Page('bl_' + id, 'bloodlines')
        p.icon = 'oath_' + id
        p.title_from = name_key('b', id)
        p.title = (en[p.title_from], langs['pt_br'].get(p.title_from, en[p.title_from]))
        p.summary = G.BL_SUMMARY[id]
        p.see = [pact_page[pact], 'oaths', 'art_casting']
        txt = G.BL_TEXT[id]
        b = L.Block('img', src='oaths/' + id)
        add_text(b, 'cap', G.BL_CAP)
        p.blocks.append(b)
        p.blocks.append(L.Block('bloodline', line=id))
        h = L.Block('h'); h.texts[''] = G.H_PLAY; p.blocks.append(h)
        for para in txt:
            b = L.Block('p'); b.texts[''] = para; p.blocks.append(b)
        h = L.Block('h'); h.texts[''] = G.H_ARTS; p.blocks.append(h)
        p.blocks.append(L.Block('arts', pact=pact, line=id))
        h = L.Block('h'); h.texts[''] = G.H_GEAR; p.blocks.append(h)
        b = L.Block('p'); b.texts[''] = G.BL_GEAR; p.blocks.append(b)
        p.blocks.append(L.Block('recipe', result='oath_' + id, max=1))
        pages.append(p)
    # bestiary
    for id, name, realm, biomes in fiends:
        p = L.Page('fiend_' + id, 'bestiary_' + ('ow' if realm == 'ow' else realm))
        p.icon = 'blood_vial'
        p.unlock = 40 if realm == 'gehena' else 0
        key = name_key('e', id)
        p.title_from = key
        p.title = (en.get(key, name), langs['pt_br'].get(key, en.get(key, name)))
        p.summary = G.FIEND_SUMMARY
        p.blocks.append(L.Block('fiend', id=id))
        pages.append(p)
    return pages


def add_text(b, sub, pair):
    b.texts[sub] = pair


# ------------------------------------------------------------------ main

def build():
    langs = {l: load_json(LANG / (l + '.json')) for l in ['en_us', 'pt_br'] + OTHER}
    pages = []
    for f in sorted(SRC.glob('*.txt')):
        pages += L.parse(f)
    pages += gen_pages(langs)
    ids = {}
    for p in pages:
        if p.id in ids:
            raise SystemExit('duplicate page id ' + p.id)
        ids[p.id] = p
    catids = [c[0] for c in CATS]
    for p in pages:
        if p.cat not in catids:
            raise SystemExit('page %s: unknown category %s' % (p.id, p.cat))
    errors = []
    keys = {}                 # lang key -> (en, pt)
    other_titles = {}         # lang -> {key: text}
    files = {}                # path -> text
    missing_shots = {}
    shots_used = {}

    # check every page's text pairs
    for p in pages:
        for i, b in enumerate(p.blocks):
            pairs = list(b.texts.items())
            for sub, (en, pt) in pairs:
                errors += L.check_markup('%s block %d' % (p.id, i), en.lstrip('='), pt.lstrip('='))
            for attr in ('items',):
                for (en, pt) in getattr(b, attr, []):
                    errors += L.check_markup('%s block %d' % (p.id, i), en, pt)
            for row in getattr(b, 'rows', []):
                for (en, pt) in row:
                    errors += L.check_markup('%s block %d' % (p.id, i), en.lstrip('='), pt.lstrip('='))

    # page json
    from PIL import Image
    for p in pages:
        for b in p.blocks:
            if b.t == 'img':
                name = b.kw['src']
                rel = name if '/' in name else 'guide/' + name
                f = TEX / (rel + '.png')
                if f.exists():
                    w, h = Image.open(f).size
                    b.kw['src'] = rel
                    b.kw['w'], b.kw['h'] = w, h
                else:
                    b.kw['src'] = rel
                    b.kw['w'], b.kw['h'] = 320, 180
                    missing_shots.setdefault(name, []).append(p.id)
                shots_used.setdefault(name, []).append(p.id)
        files['pages/%s.json' % p.id] = json.dumps(L.emit_page(p, keys), ensure_ascii=False, indent=1) + '\n'

    # index
    cats = []
    for cid, icon, (ten, tpt) in CATS:
        plist = [p for p in pages if p.cat == cid]
        entries = []
        for p in plist:
            e = {'id': p.id, 'icon': p.icon, 'title': p.title[0], 'summary': p.summary[0]}
            if p.unlock:
                e['unlock'] = p.unlock
            if p.see:
                e['see'] = p.see
            entries.append(e)
        cats.append({'id': cid, 'icon': icon, 'title': ten, 'summary': G.CAT_SUMMARY[cid][0], 'pages': entries})
        keys['noctis.guide.cat.%s.title' % cid] = (ten, tpt)
        keys['noctis.guide.cat.%s.summary' % cid] = G.CAT_SUMMARY[cid]
    for p in pages:
        if p.title_from is None:
            keys['noctis.guide.%s.title' % p.id] = p.title
        if p.summary[0] and not p.summary[0].startswith('='):
            keys['noctis.guide.%s.summary' % p.id] = p.summary
    ms = {}
    for mid, (lab, hint) in G.MILESTONES.items():
        ms[mid] = {'label': lab[0], 'hint': hint[0]}
        keys['noctis.guide.ms.%s' % mid] = lab
        keys['noctis.guide.ms.%s.hint' % mid] = hint
    start = {'0': 'welcome', '1': 'pact_vampire', '2': 'pact_werewolf', '3': 'pact_hunter'}
    for v in start.values():
        if v not in ids:
            errors.append('start page %s does not exist' % v)
    files['index.json'] = json.dumps({'start': start, 'categories': cats, 'milestones': ms}, ensure_ascii=False, indent=1) + '\n'

    # recipe index: result item -> recipe files
    rec = {}
    rdir = RES / 'data/noctis/recipe'
    for f in sorted(rdir.rglob('*.json')):
        try:
            j = load_json(f)
        except Exception:
            continue
        r = j.get('result')
        rid = r.get('id') if isinstance(r, dict) else r
        if not rid:
            continue
        rid = rid[len('noctis:'):] if rid.startswith('noctis:') else rid
        rec.setdefault(rid, []).append(f.relative_to(rdir).with_suffix('').as_posix())
    files['recipes.json'] = json.dumps(rec, ensure_ascii=False, indent=0, sort_keys=True) + '\n'

    # titles of generated pages in every language, categories in the seven others
    other = {l: {} for l in OTHER}
    for p in pages:
        if p.title_from:
            for l in OTHER:
                v = langs[l].get(p.title_from)
                if v and v != langs['en_us'].get(p.title_from):
                    other[l]['noctis.guide.%s.title' % p.id] = v
    for l in OTHER:
        for cid, tr in G.CAT_OTHER.items():
            if l in tr:
                other[l]['noctis.guide.cat.%s.title' % cid] = tr[l]
        for k, tr in G.UI_OTHER.items():
            if l in tr:
                other[l][k] = tr[l]
    # lang files
    new = {}
    for l in langs:
        d = {k: v for k, v in langs[l].items() if not k.startswith('noctis.guide.')}
        if l == 'en_us':
            for k, (en, pt) in keys.items():
                d[k] = en
        elif l == 'pt_br':
            for k, (en, pt) in keys.items():
                d[k] = pt
            # generated titles take the already translated name of the creature or bloodline
            for p in pages:
                if p.title_from:
                    v = langs['pt_br'].get(p.title_from)
                    if v:
                        d['noctis.guide.%s.title' % p.id] = v
        else:
            d.update(other[l])
        new[l] = d
    # generated titles: the English title key must exist, whatever the others do
    for p in pages:
        if p.title_from:
            new['en_us']['noctis.guide.%s.title' % p.id] = p.title[0]
    for l, d in new.items():
        files['lang/%s.json' % l] = dump_lang(d)
    shots = shots_doc(missing_shots)
    return files, errors, shots, pages, keys


def shots_doc(missing):
    lines = ['# Guide pictures still to capture', '',
             'Generated by `python tools/guide_build.py`. A page names a picture with `img: <name> | caption`. When the file',
             '`src/main/resources/assets/noctis/textures/gui/guide/<name>.png` does not exist the Guide shows an illustration',
             'placeholder card, so every page already works. Capture the pictures below with the client preview (never run it',
             'while another client or Gradle uses `run/`), then save them as PNG (at most 512 px wide, 128 colours) with',
             '`python tools/guide_images.py` (add the name to `SHOTS`) or by hand, and run `python tools/guide_build.py` again.',
             '', 'Preview command: `./gradlew.bat runClient -PnoctisPreview -PnoctisShowcase=<scene>`; shots land in `run/screenshots`.', '']
    if not missing:
        lines.append('No picture is missing.')
        return '\n'.join(lines) + '\n'
    lines += ['| Picture | Pages | How to capture |', '|---|---|---|']
    for name in sorted(missing):
        lines.append('| `%s` | %s | %s |' % (name, ', '.join('`%s`' % p for p in sorted(set(missing[name]))), G.SHOT_HOW.get(name, 'Capture in the client and crop.')))
    return '\n'.join(lines) + '\n'


def main():
    check = '--check' in sys.argv
    files, errors, shots, pages, keys = build()
    if errors:
        print('\n'.join(errors[:80]))
        print('%d error(s)' % len(errors))
        sys.exit(1)
    changed = 0
    # remove pages that no longer exist
    want = {OUT / f for f in files if not f.startswith('lang/')}
    for f in files:
        if f.startswith('lang/'):
            path = LANG / f[5:]
        else:
            path = OUT / f
        old = path.read_text(encoding='utf-8') if path.exists() else None
        if old != files[f]:
            changed += 1
            if not check:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(files[f], encoding='utf-8', newline='\n')
    pdir = OUT / 'pages'
    if pdir.exists():
        for f in pdir.glob('*.json'):
            if f not in want:
                changed += 1
                if not check:
                    f.unlink()
    sp = ROOT / 'docs' / 'GUIDE_SHOTS.md'
    if not sp.exists() or sp.read_text(encoding='utf-8') != shots:
        changed += 1
        if not check:
            sp.write_text(shots, encoding='utf-8', newline='\n')
    print('guide: %d pages, %d lang keys, %d files %s' % (len(pages), len(keys), changed, 'would change' if check else 'written'))
    if check and changed:
        sys.exit(1)


if __name__ == '__main__':
    main()
