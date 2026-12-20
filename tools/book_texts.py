"""Authored volumes (docs/INTERIORS_STRUCTURES.md, phase 7b): the books that stand on lecterns are written by hand, one text file per structure.

    python tools/book_texts.py --check [id ...]      page counts, line counts, en/pt parity, ids and sets for every structure (or the named ones); exit 1 on errors
    python tools/book_texts.py --show <id> [vol]     the pages as the book screen wraps them (both languages), for reading by eye

File `tools/book_texts/<structure id>.txt` (UTF-8). One volume is:

    === war  [war store]                           volume id, then the sign sets it hangs near (the lectern stands where those notices hung; see book_lore.sets)
    title: Orders of the Watch | Ordens da Guarda   English | Brazilian Portuguese, at most 32 characters each (the item name)
    author: Captain Rurik | Capitao Rurik           the byline, shown on the item and in the lore line (in the language of the client)
    loot: 1                                         optional: the volume may also lie in a chest of a treasury, library or study (a copy, see tools/book_loot.py); 0 = only on its lectern
    [en]
    page one (blank lines and line breaks are kept as written)
    ---
    page two
    [pt]
    ...

Pages are wrapped by the book screen (114 pixels, 14 lines); the checker uses the same glyph widths. Rules checked: 3 to 8 pages, no page above 14 lines, a page of fewer than
7 lines only as the last page (or the first, a cover), the same number of pages in both languages, no straight double quote inside a page unless balanced, no raw `\\`.
Lines starting with `#` outside a volume are comments.
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEXTS = HERE / 'book_texts'

PAGE_W = 114
PAGE_LINES = 14
MIN_PAGES, MAX_PAGES = 3, 8
SHORT = 7

# glyph widths of the default font (without the 1 pixel of spacing); every other character is 5 wide
WIDTH = {'i': 1, '.': 1, ',': 1, ':': 1, ';': 1, '!': 1, '|': 1, "'": 1, 'l': 2, '`': 2, 't': 3, ' ': 3, 'I': 3, '[': 3, ']': 3, '"': 3, '(': 3, ')': 3, '*': 3, '{': 3, '}': 3,
         'f': 4, 'k': 4, '<': 4, '>': 4, '@': 6, '~': 6, '\u00ed': 2, '\u00ec': 2, '\u00ee': 3, '\u00ef': 3}


def px(s):
    return sum(WIDTH.get(c, 5) + 1 for c in s) - 1 if s else 0


def wrap(page):
    """The lines of a page as the book screen splits them (greedy at spaces, a hard break at a newline)."""
    out = []
    for para in page.split('\n'):
        cur = ''
        for w in para.split(' '):
            t = (cur + ' ' + w) if cur else w
            if px(t) <= PAGE_W or not cur:
                cur = t
            else:
                out.append(cur)
                cur = w
        out.append(cur)
    return out


def parse(path):
    """[dict(id, sets, title=(en, pt), author=(en, pt), loot, pages=[(en, pt)], line)] of one file."""
    vols, cur, lang = [], None, None
    buf = {'en': [[]], 'pt': [[]]}

    def close():
        if cur is None:
            return
        pg = {k: ['\n'.join(p).strip('\n') for p in v] for k, v in buf.items()}
        cur['en_pages'], cur['pt_pages'] = pg['en'], pg['pt']
        vols.append(cur)

    for n, raw in enumerate(path.read_text(encoding='utf-8').split('\n'), 1):
        line = raw.rstrip('\r')
        m = re.match(r'^===\s+(\S+)\s*\[([^\]]*)\]\s*$', line)
        if m:
            close()
            cur = dict(id=m.group(1), sets=m.group(2).split(), loot=1, line=n)
            buf = {'en': [[]], 'pt': [[]]}
            lang = None
            continue
        if cur is None:
            continue
        if lang is None:
            m = re.match(r'^(title|author):\s*(.*?)\s*\|\s*(.*?)\s*$', line)
            if m:
                cur[m.group(1)] = (m.group(2), m.group(3))
                continue
            m = re.match(r'^loot:\s*(\d)\s*$', line)
            if m:
                cur['loot'] = int(m.group(1))
                continue
        if line in ('[en]', '[pt]'):
            lang = line[1:3]
            continue
        if lang is None:
            if line.strip():
                raise ValueError(f'{path.name}:{n}: text outside [en]/[pt]: {line[:40]}')
            continue
        if line == '---':
            buf[lang].append([])
        else:
            buf[lang][-1].append(line)
    close()
    for v in vols:
        v['pages'] = list(zip(v.pop('en_pages'), v.pop('pt_pages'))) if len(v['en_pages']) == len(v['pt_pages']) else None
    return vols


def load(sid):
    """The authored volumes of a structure, or None when it has no text file. A volume dict as book_lore.volumes returns it."""
    p = TEXTS / f'{sid}.txt'
    if not p.exists():
        return None
    out = []
    for v in parse(p):
        if v['pages'] is None:
            raise ValueError(f'{sid}/{v["id"]}: the English and Portuguese pages differ in number')
        out.append(dict(id=v['id'], sets=v['sets'], title=v['title'][0], titulo=v['title'][1], author=v['author'][0], autor=v['author'][1], loot=v['loot'], pages=v['pages']))
    return out


def problems(sid, src=None):
    """[(severity, text)] for one structure's file."""
    p = TEXTS / f'{sid}.txt'
    if not p.exists():
        return [('error', 'no text file')]
    out = []
    raw = parse(p)
    ids = set()
    valid = None
    if src is not None:
        import book_lore as BL
        valid = set(BL.sets(src))
    for v in raw:
        tag = f'{sid}/{v["id"]}'
        if v['id'] in ids:
            out.append(('error', f'{tag}: duplicate id'))
        ids.add(v['id'])
        for k in ('title', 'author'):
            if k not in v:
                out.append(('error', f'{tag}: no {k}'))
        if 'title' in v:
            for lg, t in zip(('en', 'pt'), v['title']):
                if not t or len(t) > 32:
                    out.append(('error', f'{tag}: {lg} title empty or over 32 characters ({len(t)})'))
        if valid is not None:
            for s in v['sets']:
                if s not in valid:
                    out.append(('error', f'{tag}: unknown set {s} (known: {sorted(valid)})'))
        if v['pages'] is None:
            out.append(('error', f'{tag}: {len(v["en_pages"])} English pages against {len(v["pt_pages"])} Portuguese'))
            continue
        n = len(v['pages'])
        if not MIN_PAGES <= n <= MAX_PAGES:
            out.append(('error', f'{tag}: {n} pages (3 to 8)'))
        for i, (en, pt) in enumerate(v['pages'], 1):
            for lg, t in (('en', en), ('pt', pt)):
                ln = wrap(t)
                if len(ln) > PAGE_LINES:
                    out.append(('error', f'{tag} p{i} {lg}: {len(ln)} lines'))
                if not t.strip():
                    out.append(('error', f'{tag} p{i} {lg}: empty page'))
                elif len(ln) < SHORT and i not in (1, n):
                    out.append(('warn', f'{tag} p{i} {lg}: only {len(ln)} lines in the middle of the book'))
                if t.count('"') % 2:
                    out.append(('error', f'{tag} p{i} {lg}: unbalanced double quote'))
                if '\\' in t or '\u2014' in t or '\u2026' in t or '\u201c' in t or '\u2019' in t:
                    out.append(('error', f'{tag} p{i} {lg}: a backslash, em dash, ellipsis or curly quote (the default font has no good glyph; use - ... and straight quotes)'))
                if lg == 'pt' and re.search(r'\b(the|and|which|was|were)\b', t):
                    out.append(('warn', f'{tag} p{i} pt: English words ({re.findall(r"the|and|which|was|were", t)[:3]})'))
    return out


def _units(t, by):
    """The text as (pieces, separators): cut at blank lines (by='p') or after sentence ends (by='s')."""
    if by == 'p':
        return t.split('\n\n'), '\n\n'
    parts = re.split(r'(?<=[.!?])(\s+)(?=[A-Z"\u00c0-\u00da\u00a1\u00bf(])', t)
    return parts[0::2], parts[1::2]


def _split(en, pt):
    """Pages of at most PAGE_LINES lines in both languages: a page that is too long is cut at the same blank line (or, failing that, the same sentence end) in both."""
    if len(wrap(en)) <= PAGE_LINES and len(wrap(pt)) <= PAGE_LINES:
        return [(en, pt)]
    for by in ('p', 's'):
        (pe, se), (pp, sp) = _units(en, by), _units(pt, by)
        if len(pe) != len(pp) or len(pe) < 2:
            continue
        joinE = (lambda xs: se.join(xs)) if by == 'p' else None
        def j(xs, seps):
            if by == 'p':
                return seps.join(xs)
            out = xs[0]
            for x, sep in zip(xs[1:], seps):
                out += sep + x
            return out
        best = None
        for k in range(1, len(pe)):
            a, b = j(pe[:k], se[:k - 1] if by == 's' else se), j(pe[k:], se[k:] if by == 's' else se)
            c, d = j(pp[:k], sp[:k - 1] if by == 's' else sp), j(pp[k:], sp[k:] if by == 's' else sp)
            sc = max(len(wrap(a)), len(wrap(b)), len(wrap(c)), len(wrap(d)))
            if best is None or sc < best[0]:
                best = (sc, (a, c), (b, d))
        return _split(*best[1]) + _split(*best[2])
    raise ValueError(f'cannot cut a page: {en[:50]!r} ({len(wrap(en))} / {len(wrap(pt))} lines)')


SENT = re.compile(r'(?<=[.!?:"])(\s+)(?=[A-Z"\u00c0-\u00da\u00a1\u00bf(])')


def _sentences(t):
    """[(sentence, separator that follows it)] of one paragraph (the last separator is empty)."""
    parts = SENT.split(t)
    return [(parts[i], parts[i + 1] if i + 1 < len(parts) else '') for i in range(0, len(parts), 2)]


def _reflow(pages):
    """Pages after the cover, repacked sentence by sentence: the text is one run of paragraphs (the same in both languages); every sentence is a unit that may start a page. Each page holds at most
    PAGE_LINES lines in both languages and the pages are as full and as even as possible. A paragraph whose sentences do not pair up between the languages is one unit."""
    units = []                      # (en, pt, en separator after, pt separator after)
    for en, pt in pages:
        pe, pp = en.split('\n\n'), pt.split('\n\n')
        if len(pe) != len(pp):
            raise ValueError(f'paragraph counts differ ({len(pe)} / {len(pp)}): {en[:40]!r}')
        for k, (a, b) in enumerate(zip(pe, pp)):
            sa, sb = _sentences(a), _sentences(b)
            last = k == len(pe) - 1
            if len(sa) != len(sb):
                sa, sb = [(a, '')], [(b, '')]
            for j, ((x, xs), (y, ys)) in enumerate(zip(sa, sb)):
                end = j == len(sa) - 1
                units.append((x, y, '\n\n' if end else xs, '\n\n' if end else ys))
    n = len(units)

    def text(i, j):
        e = ''.join(u[0] + u[2] for u in units[i:j - 1]) + units[j - 1][0]
        p = ''.join(u[1] + u[3] for u in units[i:j - 1]) + units[j - 1][1]
        return e, p
    INF = 10 ** 9
    best = [INF] * (n + 1)
    prev = [0] * (n + 1)
    best[0] = 0
    for j in range(1, n + 1):
        for i in range(j - 1, -1, -1):
            e, p = text(i, j)
            L = max(len(wrap(e)), len(wrap(p)))
            if L > PAGE_LINES:
                break
            slack = PAGE_LINES - L
            c = best[i] + (0 if j == n else slack ** 2 + (0 if units[j - 1][2] == '\n\n' else 22)) + 12
            if c < best[j]:
                best[j], prev[j] = c, i
    out, j = [], n
    while j > 0:
        i = prev[j]
        out.append(text(i, j))
        j = i
    return out[::-1]


def fix(sid):
    """Rewrites tools/book_texts/<id>.txt: the first page of every volume (the cover) stays; the rest is repacked by _reflow (paragraphs are never reordered or cut across pages)."""
    p = TEXTS / f'{sid}.txt'
    head = []
    for ln in p.read_text(encoding='utf-8').split('\n'):
        if ln.startswith('==='):
            break
        head.append(ln)
    out = ['\n'.join(head).rstrip('\n'), '']
    for v in parse(p):
        if v['pages'] is None:
            raise ValueError(f'{sid}/{v["id"]}: page counts differ, cut by hand')
        cover = v['pages'][:1]
        pages = []
        for en, pt in cover:
            pages += _split(en, pt)
        pages += _reflow(v['pages'][1:]) if v['pages'][1:] else []
        out.append(f'=== {v["id"]}  [{" ".join(v["sets"])}]')
        out.append(f'title: {v["title"][0]} | {v["title"][1]}')
        out.append(f'author: {v["author"][0]} | {v["author"][1]}')
        if v['loot'] != 1:
            out.append(f'loot: {v["loot"]}')
        for lg, i in (('en', 0), ('pt', 1)):
            out.append(f'[{lg}]')
            out.append('\n---\n'.join(pg[i] for pg in pages))
        out.append('')
    p.write_text('\n'.join(out), encoding='utf-8')


def show(sid, only=None):
    for v in parse(TEXTS / f'{sid}.txt'):
        if only and v['id'] != only:
            continue
        print(f'\n===== {sid}/{v["id"]}  {v["title"][0]} | {v["title"][1]}  by {v["author"][0]} / {v["author"][1]}  sets {v["sets"]}')
        for lg, k in (('en', 0), ('pt', 1)):
            for i, pg in enumerate(v['pages'], 1):
                ln = wrap(pg[k])
                print(f'--- {lg} page {i} ({len(ln)} lines)')
                print('\n'.join(ln))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if '--fix' in sys.argv:
        for sid in args:
            fix(sid)
        return
    if '--show' in sys.argv:
        show(args[0], args[1] if len(args) > 1 else None)
        return
    sys.path.insert(0, str(HERE))
    import book_lore as BL
    ids = args or sorted(p.stem for p in TEXTS.glob('*.txt'))
    errs = 0
    nv = npg = 0
    for sid in ids:
        pr = problems(sid, BL.Src(sid))
        for sev, t in pr:
            print(sev, t)
            errs += sev == 'error'
        vs = load(sid) if not any(s == 'error' for s, _ in pr) else []
        nv += len(vs or [])
        npg += sum(len(v['pages']) for v in vs or [])
        print(f'{sid:22s} {len(vs or []):3d} volumes {sum(len(v["pages"]) for v in vs or []):4d} pages')
    print(f'{nv} volumes, {npg} pages, {errs} errors')
    sys.exit(1 if errs else 0)


if __name__ == '__main__':
    main()
