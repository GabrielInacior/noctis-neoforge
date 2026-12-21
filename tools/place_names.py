"""Place-name generator, lexicon builder and checker (docs/PLACE_NAMES.md).

The generator is written twice, here and in src/main/java/br/noctis/PlaceNames.java, with the same integer arithmetic, so
that the same world seed and structure position give the same name in both. src/gametest/resources/place_names_golden.json holds
forty names made here; PlaceNamesTest compares them with the Java output.

  python tools/place_names.py --build            write lexicon.json and the noctis.place.* keys of en_us and pt_br
  python tools/place_names.py --check            lexicon current, every structure listed, patterns sound, no ugly or
                                                 blocked name in 20000 draws, 5000 placements unique, golden file current
  python tools/place_names.py --samples [N]      N names per culture and per kind (default 200 per culture)
  python tools/place_names.py --golden           rewrite docs/data/place_names_golden.json
  python tools/place_names.py --sheet            rewrite the sample block of docs/PLACE_NAMES.md
  python tools/place_names.py --name SEED SID CX CZ   one name
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import place_lex_text as TX  # noqa: E402
import place_lex_words as WD  # noqa: E402

ROOT = HERE.parent
LEXICON = ROOT / 'src/main/resources/data/noctis/places/lexicon.json'
LANG = ROOT / 'src/main/resources/assets/noctis/lang'
STRUCT_DIR = ROOT / 'src/main/resources/data/noctis/worldgen/structure'
GOLDEN = ROOT / 'src/gametest/resources/place_names_golden.json'
DOC = ROOT / 'docs/PLACE_NAMES.md'
M = (1 << 64) - 1
GOLD = 0x9E3779B97F4A7C15
TITLE_PERCENT = 30
MAX_ATTEMPTS = 24


# ------------------------------------------------------------------------------------------------ the generator (mirrored in Java)
def mix(z):
    z = (z + GOLD) & M
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & M
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & M
    return z ^ (z >> 31)


def fnv(s):
    h = 0xcbf29ce484222325
    for b in s.encode('utf8'):
        h = ((h ^ b) * 0x100000001b3) & M
    return h


class Rng:
    def __init__(self, seed):
        self.s = seed & M

    def next(self):
        self.s = (self.s + GOLD) & M
        z = self.s
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & M
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & M
        return z ^ (z >> 31)

    def below(self, n):
        return self.next() % n


def place_seed(world_seed, sid, cx, cz, attempt):
    h = mix(world_seed & M)
    h = mix(h ^ fnv(sid))
    h = mix(h ^ (((cx & 0xFFFFFFFF) << 32) | (cz & 0xFFFFFFFF)))
    return mix(h ^ (attempt & M))


VOWELS = set('aeiouy')


def ugly(word):
    """True when a lowercase word is hard to say or too long."""
    n = len(word)
    if n < 4 or n > 11:
        return True
    if not any(c in VOWELS for c in word):
        return True
    run = 0
    kind = None
    for i, c in enumerate(word):
        if i >= 2 and c == word[i - 1] == word[i - 2]:
            return True
        v = c in VOWELS
        if v == kind:
            run += 1
        else:
            kind, run = v, 1
        if kind is False and run > 3:
            return True
        if kind is True and run > 2:
            return True
    half = n // 2
    return n % 2 == 0 and word[:half] == word[half:]


def blocked(proper, lex):
    low = proper.lower()
    flat = low.replace(' ', '')
    if any(s in flat for s in lex['block']['sub']):
        return True
    return any(wd in lex['block']['word'] for wd in low.split(' '))


def cap(s):
    return s[:1].upper() + s[1:]


def kind_flags(lex, kind):
    f = ''.join(sorted({p[1] for p in lex['kinds'][kind]['pat']}))
    return f


def build_word(lex, culture, form, rng):
    """Returns (proper, saint gender or '')."""
    words = []
    gender = ''
    cur = ''
    for part in form[2]:
        fused = part.startswith('~')
        lst = lex['words'][culture][part.lstrip('~')]
        entry = lst[rng.below(len(lst))]
        if ':' in entry:
            entry, gender = entry.split(':')
        if fused and cur:
            if cur[-1] == entry[0]:
                entry = entry[1:]
            cur += entry
        else:
            if cur:
                words.append(cur)
            cur = entry
    words.append(cur)
    return ' '.join(cap(x) for x in words), gender


def generate(lex, world_seed, sid, cx, cz, attempt=0):
    """One name for a structure start. Pure: no state, no clock."""
    culture, kind = lex['struct'][sid]
    rng = Rng(place_seed(world_seed, sid, cx, cz, attempt))
    flags = kind_flags(lex, kind)
    usable = [f for f in lex['forms'][culture] if f[1] == '' or (f[1] == 'p' and 'p' in flags) or (f[1] == 's' and ('m' in flags or 'f' in flags))]
    total = sum(f[0] for f in usable)
    proper, gender, form = '', '', usable[0]
    for _ in range(64):
        roll = rng.below(total)
        for form in usable:
            roll -= form[0]
            if roll < 0:
                break
        proper, gender = build_word(lex, culture, form, rng)
        words = proper.lower().split(' ')
        if len(proper) <= 26 and not any(ugly(x) for x in words) and not blocked(proper, lex):
            break
    need = 'p' if form[1] == 'p' else (gender if form[1] == 's' else '')
    pats = [i for i, p in enumerate(lex['kinds'][kind]['pat']) if p[1] == need]
    pat = pats[rng.below(len(pats))]
    title = -1
    if lex['kinds'][kind]['t'] and culture in lex['titles'] and rng.below(100) < TITLE_PERCENT:
        title = rng.below(len(lex['titles'][culture]))
    return {'proper': proper, 'pat': pat, 'title': title, 'gender': gender, 'seed': rng.next(), 'culture': culture, 'kind': kind}


def roman(n):
    out = ''
    for v, s in ((10, 'X'), (9, 'IX'), (5, 'V'), (4, 'IV'), (1, 'I')):
        while n >= v:
            out += s
            n -= v
    return out


def assign(lex, world_seed, sid, cx, cz, used):
    """The name the registry gives: the first attempt whose proper noun is not in `used` (a set of lowercase strings)."""
    for attempt in range(MAX_ATTEMPTS):
        g = generate(lex, world_seed, sid, cx, cz, attempt)
        if g['proper'].lower() not in used:
            g['attempt'] = attempt
            return g
    g = generate(lex, world_seed, sid, cx, cz, 0)
    n = 2
    while (g['proper'] + ' ' + roman(n)).lower() in used:
        n += 1
    g['proper'] += ' ' + roman(n)
    g['attempt'] = MAX_ATTEMPTS
    return g


def blurb(lex, g):
    """Founder, year and template index of the founding line."""
    rng = Rng(g['seed'])
    c = g['culture']
    w = lex['words'][c]
    given = w['given'][rng.below(len(w['given']))].split(':')[0]
    sur = w['surn'][rng.below(len(w['surn']))] if 'surn' in w else ''
    with_sur = rng.below(100) < 60
    founder = cap(given) + (' ' + cap(sur) if with_sur and sur else '')
    year = 100 + rng.below(900)
    tpl = rng.below(len(lex['found'][c]))
    return founder, year, tpl


def render(lex, g, lang='en', full=False):
    """The name as a string in en or pt (the Java side builds a Component from the same pieces)."""
    pats = TX.KINDS[g['kind']]['pat'] if lang == 'pt' else None
    en = lex['kinds'][g['kind']]['pat'][g['pat']][0]
    text = (pats[g['pat']][1] if lang == 'pt' else en).replace('%s', g['proper'])
    if full and g['title'] >= 0:
        t = TX.TITLES[g['culture']][g['title']]
        text += ' ' + (t[1] if lang == 'pt' else t[0])
    return text


# ------------------------------------------------------------------------------------------------ the lexicon file
def build_lexicon():
    words = {}
    for c in WD.CULTURES:
        words[c] = {k: list(dict.fromkeys(v)) for k, v in WD.LEX[c].items() if k != 'forms'}
    forms = {c: [[w, k, parts] for (w, k, parts) in WD.LEX[c]['forms']] for c in WD.CULTURES}
    kinds = {k: {'t': 't' in v['flags'], 'pat': [[p[0], p[2] if len(p) > 2 else ''] for p in v['pat']]} for k, v in TX.KINDS.items()}
    struct = {'noctis:' + k: list(v) for k, v in sorted(TX.STRUCT.items())}
    struct.update({k: list(v) for k, v in sorted(TX.VANILLA.items())})
    return {
        'v': 1, 'cultures': WD.CULTURES, 'words': words, 'forms': forms, 'kinds': kinds, 'struct': struct,
        'titles': {c: [t[0] for t in v] for c, v in TX.TITLES.items()},
        'found': {c: [t[0] for t in v] for c, v in TX.FOUNDING.items()},
        'nouns': {k: v['noun'][0] for k, v in TX.KINDS.items()}, 'sub': {c: v[0] for c, v in TX.SUBTITLE.items()},
        'hue': TX.HUE, 'block': {'sub': WD.BLOCK_SUBSTR, 'word': WD.BLOCK_WORD},
    }


def lexicon_json(lex):
    return json.dumps(lex, ensure_ascii=False, separators=(',', ':'), sort_keys=True) + '\n'


def lang_entries():
    en, pt = {}, {}
    for k, v in TX.KINDS.items():
        en['noctis.place.noun.' + k], pt['noctis.place.noun.' + k] = v['noun']
        for i, p in enumerate(v['pat']):
            en['noctis.place.%s.%d' % (k, i)], pt['noctis.place.%s.%d' % (k, i)] = p[0], p[1]
    for c, v in TX.TITLES.items():
        for i, t in enumerate(v):
            en['noctis.place.title.%s.%d' % (c, i)], pt['noctis.place.title.%s.%d' % (c, i)] = t
    for c, t in TX.SUBTITLE.items():
        en['noctis.place.sub.' + c], pt['noctis.place.sub.' + c] = t
    for c, v in TX.FOUNDING.items():
        for i, t in enumerate(v):
            en['noctis.place.found.%s.%d' % (c, i)], pt['noctis.place.found.%s.%d' % (c, i)] = t
    return en, pt


def write_lang():
    en, pt = lang_entries()
    for name, entries in (('en_us', en), ('pt_br', pt)):
        p = LANG / (name + '.json')
        d = json.loads(p.read_text(encoding='utf8'))
        d = {k: v for k, v in d.items() if not k.startswith('noctis.place.')}
        d.update(entries)
        p.write_text(json.dumps(d, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf8')
    return len(en)


# ------------------------------------------------------------------------------------------------ checks
def sim_world(lex, seed, n, sids):
    used, out = set(), []
    for i in range(n):
        sid = sids[(i * 7 + seed) % len(sids)]
        cx, cz = (i * 37 + seed * 3) % 4000 - 2000, (i * 91 + seed) % 4000 - 2000
        g = assign(lex, seed, sid, cx, cz, used)
        used.add(g['proper'].lower())
        out.append((sid, g))
    return out


def raw_collisions(lex, seed, n, sids):
    seen, dup = set(), 0
    for i in range(n):
        sid = sids[(i * 7 + seed) % len(sids)]
        g = generate(lex, seed, sid, (i * 37) % 4000 - 2000, (i * 91 + seed) % 4000 - 2000, 0)
        k = g['proper'].lower()
        dup += k in seen
        seen.add(k)
    return dup


def golden_rows(lex):
    sids = sorted(lex['struct'])
    rows = []
    for i in range(40):
        seed = [123456789, -987654321, 0, 7777777777][i % 4]
        sid = sids[(i * 11) % len(sids)]
        cx, cz = (i * 53) % 700 - 350, (i * 29 + 5) % 700 - 350
        g = generate(lex, seed, sid, cx, cz, i % 3)
        founder, year, tpl = blurb(lex, g)
        rows.append({'seed': seed, 'sid': sid, 'cx': cx, 'cz': cz, 'attempt': i % 3, 'proper': g['proper'], 'pat': g['pat'], 'title': g['title'],
                     'gender': g['gender'], 'blurbSeed': g['seed'] - (1 << 64) if g['seed'] >= 1 << 63 else g['seed'],
                     'founder': founder, 'year': year, 'tpl': tpl, 'en': render(lex, g, 'en', True), 'pt': render(lex, g, 'pt', True)})
    return rows


def check():
    errs = []
    lex = build_lexicon()
    if not LEXICON.exists() or LEXICON.read_text(encoding='utf8') != lexicon_json(lex):
        errs.append('lexicon.json is out of date (python tools/place_names.py --build)')
    files = {p.stem for p in STRUCT_DIR.glob('*.json')}
    for f in sorted(files - set(TX.STRUCT)):
        errs.append('structure %s has no culture and kind in place_lex_text.STRUCT' % f)
    for f in sorted(set(TX.STRUCT) - files):
        errs.append('STRUCT lists %s, which is not a structure' % f)
    for s, (c, k) in list(lex['struct'].items()):
        if c not in WD.CULTURES or k not in TX.KINDS:
            errs.append('%s: unknown culture or kind %s/%s' % (s, c, k))
    for k, v in TX.KINDS.items():
        flags = {p[2] if len(p) > 2 else '' for p in v['pat']}
        if '' not in flags:
            errs.append('kind %s has no plain pattern' % k)
        for p in v['pat']:
            if p[0].count('%s') != 1 or p[1].count('%s') != 1:
                errs.append('kind %s pattern %r needs exactly one %%s in both languages' % (k, p))
            if p[0] == p[1] and p[0] != '%s':
                errs.append('kind %s pattern %r is not translated' % (k, p))
    for c in WD.CULTURES:
        for form in WD.LEX[c]['forms']:
            for part in form[2]:
                if part.lstrip('~') not in WD.LEX[c]:
                    errs.append('%s form uses missing list %s' % (c, part))
        n = sum(len(set(v)) for k, v in WD.LEX[c].items() if k != 'forms')
        if n < 300:
            errs.append('%s has only %d word parts (300 wanted)' % (c, n))
        for k, v in WD.LEX[c].items():
            if k != 'forms' and len(set(v)) != len(v):
                errs.append('%s.%s has duplicates' % (c, k))
            if k != 'forms':
                for e in v:
                    if not re.fullmatch(r"[a-z]+(:[mf])?", e):
                        errs.append('%s.%s: bad entry %r' % (c, k, e))
    for c in TX.TITLES:
        if c not in lex['found']:
            errs.append('no founding lines for %s' % c)
    for c in WD.CULTURES:
        if c not in TX.FOUNDING or c not in TX.SUBTITLE or c not in TX.HUE:
            errs.append('culture %s lacks founding lines, subtitle or hue' % c)
    for c, v in TX.FOUNDING.items():
        for e, p in v:
            if sorted(re.findall(r'%\d\$s', e)) != sorted(re.findall(r'%\d\$s', p)):
                errs.append('founding line placeholders differ: %r' % e)
    # no ugly or blocked draw
    sids = sorted(lex['struct'])
    bad = 0
    longest = 0
    for seed in (1, 2, 3, 4):
        for i in range(5000):
            sid = sids[(i * 7) % len(sids)]
            g = generate(lex, seed, sid, i * 5 - 9000, i * 3 - 4000, 0)
            words = g['proper'].lower().split(' ')
            longest = max(longest, len(g['proper']))
            if not g['proper'] or any(ugly(x) for x in words) or blocked(g['proper'], lex) or len(g['proper']) > 26:
                bad += 1
    if bad:
        errs.append('%d of 20000 draws are empty, ugly or blocked' % bad)
    # uniqueness through the registry rule
    for seed in (11, 12, 13):
        names = [g['proper'].lower() for _, g in sim_world(lex, seed, 5000, sids)]
        if len(set(names)) != len(names):
            errs.append('seed %d: 5000 placements are not unique' % seed)
    if GOLDEN.exists() and json.loads(GOLDEN.read_text(encoding='utf8')) != golden_rows(lex):
        errs.append('golden file is out of date (python tools/place_names.py --golden)')
    elif not GOLDEN.exists():
        errs.append('golden file missing (python tools/place_names.py --golden)')
    en, pt = lang_entries()
    for name, entries in (('en_us', en), ('pt_br', pt)):
        d = json.loads((LANG / (name + '.json')).read_text(encoding='utf8'))
        miss = [k for k, v in entries.items() if d.get(k) != v]
        if miss:
            errs.append('%s lacks or differs on %d noctis.place keys (python tools/place_names.py --build)' % (name, len(miss)))
    raw = sum(raw_collisions(lex, s, 5000, sids) for s in (11, 12, 13)) / 3
    print('place_names: %d word parts, %d kinds, %d structures, longest name %d, raw collisions in 5000 draws %.0f, golden %d' % (
        sum(len(set(v)) for c in WD.CULTURES for k, v in WD.LEX[c].items() if k != 'forms'), len(TX.KINDS), len(lex['struct']), longest, raw, len(golden_rows(lex))))
    for e in errs:
        print('place_names: ERROR', e)
    return 1 if errs else 0


def samples(n_per_culture):
    lex = build_lexicon()
    sids = sorted(lex['struct'])
    for c in WD.CULTURES:
        print('==', c)
        mine = [s for s in sids if lex['struct'][s][0] == c]
        used, out = set(), []
        for i in range(n_per_culture):
            sid = mine[i % len(mine)]
            g = assign(lex, 4242, sid, i * 13 - 700, i * 17 - 900, used)
            used.add(g['proper'].lower())
            out.append(render(lex, g, 'en', True))
        for i in range(0, len(out), 4):
            print('   ' + ' | '.join(out[i:i + 4]))


def sheet():
    lex = build_lexicon()
    sids = sorted(lex['struct'])
    rows = ['<!-- sample:begin (python tools/place_names.py --sheet) -->', '',
            'Names made for world seed 4242, eight per culture, in English and Brazilian Portuguese. The proper noun is the same in both.', '',
            '| Culture | Structure | English | Português |', '|---|---|---|---|']
    used = set()
    for c in WD.CULTURES:
        mine = [s for s in sids if lex['struct'][s][0] == c]
        for i in range(8):
            sid = mine[i % len(mine)]
            g = assign(lex, 4242, sid, i * 41 - 300, i * 23 + 100, used)
            used.add(g['proper'].lower())
            rows.append('| %s | `%s` | %s | %s |' % (c, sid.replace('noctis:', ''), render(lex, g, 'en', True), render(lex, g, 'pt', True)))
    rows += ['', '<!-- sample:end -->']
    text = DOC.read_text(encoding='utf8') if DOC.exists() else ''
    block = '\n'.join(rows)
    if '<!-- sample:begin' in text:
        text = re.sub(r'<!-- sample:begin.*?<!-- sample:end -->', lambda m: block, text, flags=re.S)
    else:
        text += '\n' + block + '\n'
    DOC.write_text(text, encoding='utf8')


def main():
    a = sys.argv[1:]
    if not a or a[0] == '--check':
        sys.exit(check())
    if a[0] == '--build':
        lex = build_lexicon()
        LEXICON.parent.mkdir(parents=True, exist_ok=True)
        LEXICON.write_text(lexicon_json(lex), encoding='utf8')
        n = write_lang()
        GOLDEN.parent.mkdir(parents=True, exist_ok=True)
        GOLDEN.write_text(json.dumps(golden_rows(lex), ensure_ascii=False, indent=1) + '\n', encoding='utf8')
        print('place_names: wrote lexicon.json (%d bytes), %d lang keys, golden file' % (len(lexicon_json(lex)), n))
    elif a[0] == '--samples':
        samples(int(a[1]) if len(a) > 1 else 200)
    elif a[0] == '--golden':
        GOLDEN.write_text(json.dumps(golden_rows(build_lexicon()), ensure_ascii=False, indent=1) + '\n', encoding='utf8')
    elif a[0] == '--sheet':
        sheet()
    elif a[0] == '--name':
        lex = build_lexicon()
        g = generate(lex, int(a[1]), a[2], int(a[3]), int(a[4]))
        print(render(lex, g, 'en', True), '|', render(lex, g, 'pt', True), g)
    else:
        print(__doc__)


if __name__ == '__main__':
    main()
